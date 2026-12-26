"""Core PDF rendering, search, TOC, text block editing, reflow, and burn-in engine."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from functools import lru_cache
import html as html_lib
from html.parser import HTMLParser
import io
import math
import re
import uuid

import pymupdf

from app.core.document_ops import (
    _hex_to_rgb01,
    apply_bates_to_doc,
    normalize_bates_config,
    strip_bates_from_doc,
)
from app.core.fonts import (
    collect_tounicode_xrefs,
    get_font_resources_for_html,
    repair_pdf_tounicode_cmaps,
    resolve_mupdf_font,
    resolve_pdf_font_name,
)
from app.core.ligatures import heal_pdf_text
from app.core.models import (
    FloatingTextBox,
    InkStroke,
    RedactionBox,
    SearchHit,
    ShapeItem,
    StampItem,
    StickyNote,
    TextBlock,
    TextEditOp,
    TextMarkup,
    WhiteoutBox,
)

SAFE_TOP_MARGIN = 40.0
SAFE_BOTTOM_MARGIN = 36.0
PARA_GAP = 8.0


def compile_text_pattern(
    query: str,
    case_sensitive: bool = False,
    whole_word: bool = False,
) -> re.Pattern[str]:
    """Compile a literal search regex with optional case sensitivity and whole-word boundaries."""
    escaped = re.escape(query)
    if whole_word:
        escaped = rf"(?<!\w){escaped}(?!\w)"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(escaped, flags)


_HTML_BLOCK_BREAK_RE = re.compile(
    r"^<\s*(?:/?(?:p|div|li|tr|td|th|h[1-6]|blockquote|pre)|br)\b", re.I
)


def _replace_in_html_text(
    html_str: str,
    pattern: re.Pattern[str],
    replacement: str,
    replace_all: bool = True,
    match_index: int = 0,
) -> tuple[str, int]:
    """Replace regex matches across inline HTML tags while preserving block/line boundaries."""
    tokens = re.split(r"(<[^>]+>)", html_str or "")
    raw_segs: list[str] = []
    plain_segs: list[str] = []
    offsets: list[tuple[int, int]] = []
    joined_parts: list[str] = []
    pos = 0
    for idx, tok in enumerate(tokens):
        if idx % 2 == 1:
            if _HTML_BLOCK_BREAK_RE.match(tok) and pos > 0 and not joined_parts[-1].endswith("\n"):
                joined_parts.append("\n")
                pos += 1
        else:
            raw_segs.append(tok)
            ps = html_lib.unescape(tok).replace("\xa0", " ")
            plain_segs.append(ps)
            offsets.append((pos, pos + len(ps)))
            joined_parts.append(ps)
            pos += len(ps)
    joined = "".join(joined_parts)
    matches = list(pattern.finditer(joined))
    if not matches:
        return html_str, 0
    if not replace_all:
        pick = match_index if 0 <= match_index < len(matches) else 0
        matches = [matches[pick]]

    modified = [False] * len(plain_segs)
    for m in reversed(matches):
        ms, me = m.start(), m.end()
        first_hit = True
        for i, (os_, oe_) in enumerate(offsets):
            if oe_ <= ms or os_ >= me:
                continue
            rel_s = max(0, ms - os_)
            rel_e = min(oe_ - os_, me - os_)
            seg_txt = plain_segs[i]
            if first_hit:
                plain_segs[i] = seg_txt[:rel_s] + replacement + seg_txt[rel_e:]
                first_hit = False
            else:
                plain_segs[i] = seg_txt[:rel_s] + seg_txt[rel_e:]
            modified[i] = True

    out_tokens: list[str] = []
    for idx, tok in enumerate(tokens):
        if idx % 2 == 1:
            out_tokens.append(tok)
        else:
            seg_i = idx // 2
            out_tokens.append(html_lib.escape(plain_segs[seg_i]) if modified[seg_i] else tok)
    return "".join(out_tokens), len(matches)


def _html_to_plain_text(html_str: str) -> str:
    """Extract space-separated plain text from HTML while preserving paragraph boundaries."""
    tokens = re.split(r"(<[^>]+>)", html_str or "")
    parts: list[str] = []
    for idx, tok in enumerate(tokens):
        if idx % 2 == 1:
            if re.match(r"^<\s*(?:/(?:p|div|li|h[1-6]|tr)|br\b)", tok, re.I):
                parts.append(" ")
        elif tok:
            parts.append(html_lib.unescape(tok))
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def qt_html_to_clean_html(
    raw_html: str,
    default_font: str = "Liberation Sans",
    default_size_pt: float = 12.0,
    default_color: str = "#000000",
    line_height_ratio: float = 1.25,
) -> str:
    """
    Convert Qt QTextEdit HTML into clean HTML+CSS suitable for MuPDF Story/insert_htmlbox
    while preserving bold, italic, underline, strikethrough, colors, font sizes, and alignment.
    """
    body_match = re.search(r"<body([^>]*)>(.*)</body>", raw_html or "", re.S | re.I)
    body_attrs = body_match.group(1) if body_match else ""
    inner = body_match.group(2).strip() if body_match else (raw_html or "").strip()

    extra_body_css = ""
    if re.search(r"font-weight\s*:\s*(?:bold|[6-9]\d{2})\b", body_attrs, re.I):
        extra_body_css += "font-weight:bold;"
    if re.search(r"font-style\s*:\s*italic\b", body_attrs, re.I):
        extra_body_css += "font-style:italic;"
    dec_parts = [
        kw
        for dec_m in re.finditer(r"text-decoration\s*:\s*([^;\"']+)", body_attrs, re.I)
        for kw in ("underline", "line-through")
        if re.search(rf"\b{kw}\b", dec_m.group(1), re.I)
    ]
    if dec_parts:
        extra_body_css += f"text-decoration:{' '.join(dict.fromkeys(dec_parts))};"

    inner = re.sub(r"-qt-[a-zA-Z0-9-]+\s*:[^;\"]*;?", "", inner)
    inner = re.sub(r"margin-(?:top|bottom|left|right)\s*:\s*\d+(?:\.\d+)?px\s*;?", "", inner)
    inner = re.sub(r"text-indent\s*:\s*0(?:px|pt)?\s*;?", "", inner)
    inner = re.sub(r'font-family\s*:\s*(?:"|&quot;)([^"&]+?)(?:"|&quot;)', r"font-family:'\1'", inner)
    inner = re.sub(r"<p([^>]*)>\s*(?:<br\s*/?>)?\s*</p>", r"<p\1>&nbsp;</p>", inner, flags=re.I)

    return (
        f'<div style="font-family:\'{html_lib.escape(default_font)}\',sans-serif;'
        f'font-size:{default_size_pt:.1f}pt;color:{html_lib.escape(default_color)};'
        f'line-height:{line_height_ratio:.2f};{extra_body_css}">{inner}</div>'
    )


@lru_cache(maxsize=512)
def _measure_html_height_cached(clean_html: str, width_tenths: int) -> float:
    css, arch = get_font_resources_for_html(clean_html)
    story = pymupdf.Story(html=clean_html, user_css=css, archive=arch)
    rect = pymupdf.Rect(0, 0, max(30.0, width_tenths / 10.0), 100000.0)
    _more, filled = story.place(rect)
    if filled[3] <= filled[1]:
        return 14.0
    return float(filled[3] - filled[1]) + 2.0


def measure_html_height(clean_html: str, width_pt: float) -> float:
    """Measure the height in PDF points required to render clean_html at width_pt."""
    if not clean_html or not clean_html.strip():
        return 14.0
    return _measure_html_height_cached(clean_html, int(round(max(30.0, width_pt) * 10.0)))


_BLOCK_TAGS = frozenset({"p", "ul", "ol", "div", "blockquote", "pre", "h1", "h2", "h3", "h4", "h5", "h6", "table"})
_VOID_HTML_TAGS = frozenset({"br", "hr", "img", "input", "meta", "link", "wbr"})


class _TopLevelBlockSplitter(HTMLParser):
    """Split an HTML fragment into top-level block elements without stripping styling."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.blocks: list[str] = []
        self._tag_stack: list[str] = []
        self._current: list[str] = []
        self._stray: list[str] = []

    def _flush_stray(self) -> None:
        text = "".join(self._stray).strip()
        self._stray.clear()
        if text:
            self.blocks.append(f"<p>{text}</p>")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tl = tag.lower()
        raw = self.get_starttag_text() or f"<{tag}>"
        if not self._tag_stack and tl in _BLOCK_TAGS:
            self._flush_stray()
            self._tag_stack.append(tl)
            self._current = [raw]
            return
        if self._tag_stack:
            self._current.append(raw)
            if tl not in _VOID_HTML_TAGS:
                self._tag_stack.append(tl)
        else:
            if tl == "br":
                self._flush_stray()
            else:
                self._stray.append(raw)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        raw = self.get_starttag_text() or f"<{tag}/>"
        if self._tag_stack:
            self._current.append(raw)
        else:
            self._stray.append(raw)

    def handle_endtag(self, tag: str) -> None:
        tl = tag.lower()
        if self._tag_stack:
            self._current.append(f"</{tag}>")
            for idx in range(len(self._tag_stack) - 1, -1, -1):
                if self._tag_stack[idx] == tl:
                    del self._tag_stack[idx:]
                    break
            if not self._tag_stack:
                self.blocks.append("".join(self._current))
                self._current = []
        else:
            self._stray.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self._tag_stack:
            self._current.append(data)
        else:
            self._stray.append(data)

    def handle_entityref(self, name: str) -> None:
        self.handle_data(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.handle_data(f"&#{name};")

    def close(self) -> None:
        super().close()
        if self._current:
            for tag in reversed(self._tag_stack):
                self._current.append(f"</{tag}>")
            self.blocks.append("".join(self._current))
            self._current = []
            self._tag_stack.clear()
        self._flush_stray()


class _InlineHTMLTokenizer(HTMLParser):
    """Tokenize inline HTML into (open_tag_stack, raw_token, is_break, is_ws) entries."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.tokens: list[tuple[tuple[tuple[str, str], ...], str, bool, bool]] = []
        self._stack: list[tuple[str, str]] = []
        self._buf: list[str] = []

    def _flush_buf(self) -> None:
        if not self._buf:
            return
        chunk = "".join(self._buf)
        self._buf.clear()
        stack_snap = tuple(self._stack)
        for piece in re.findall(r"[^ \t\r\n]+[ \t\r\n]*|[ \t\r\n]+", chunk):
            if piece:
                self.tokens.append((stack_snap, piece, False, piece.strip(" \t\r\n") == ""))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._flush_buf()
        tl = tag.lower()
        raw = self.get_starttag_text() or f"<{tag}>"
        if tl in _VOID_HTML_TAGS:
            self.tokens.append((tuple(self._stack), raw, tl == "br", False))
        else:
            self._stack.append((tl, raw))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._flush_buf()
        tl = tag.lower()
        raw = self.get_starttag_text() or f"<{tag}/>"
        self.tokens.append((tuple(self._stack), raw, tl == "br", False))

    def handle_endtag(self, tag: str) -> None:
        self._flush_buf()
        tl = tag.lower()
        for idx in range(len(self._stack) - 1, -1, -1):
            if self._stack[idx][0] == tl:
                del self._stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        self._buf.append(data)

    def handle_entityref(self, name: str) -> None:
        self._buf.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self._buf.append(f"&#{name};")

    def close(self) -> None:
        super().close()
        self._flush_buf()


def _parse_top_level_blocks(html_fragment: str) -> list[str]:
    splitter = _TopLevelBlockSplitter()
    splitter.feed(html_fragment or "")
    splitter.close()
    return splitter.blocks


def _extract_outer_html_wrapper(
    clean_html: str,
    default_font: str,
    default_size_pt: float,
    default_color: str,
    line_height_ratio: float,
) -> tuple[str, str, str]:
    default_open = (
        f"<div style=\"font-family:'{html_lib.escape(default_font)}',sans-serif;"
        f'font-size:{default_size_pt:.1f}pt;color:{html_lib.escape(default_color)};'
        f'line-height:{line_height_ratio:.2f};">'
    )
    raw = (clean_html or "").strip()
    top = _parse_top_level_blocks(raw)
    if len(top) == 1:
        m = re.match(r"^(<div\b[^>]*>)(.*)(</div>)$", top[0], re.S | re.I)
        if m:
            return m.group(1), m.group(3), m.group(2)
    return default_open, "</div>", raw


def _render_inline_tokens(
    tokens: list[tuple[tuple[tuple[str, str], ...], str, bool, bool]],
    *,
    trim_start: bool = False,
    trim_end: bool = False,
) -> str:
    start = 0
    end = len(tokens)
    if trim_start:
        while start < end and (tokens[start][2] or tokens[start][3]):
            start += 1
    if trim_end:
        while end > start and (tokens[end - 1][2] or tokens[end - 1][3]):
            end -= 1
    sliced = list(tokens[start:end])
    if not sliced:
        return ""
    if trim_start:
        st0, piece0, br0, ws0 = sliced[0]
        if not br0:
            sliced[0] = (st0, piece0.lstrip(" \t\r\n"), br0, ws0)
    if trim_end:
        stl, piecel, brl, wsl = sliced[-1]
        if not brl:
            sliced[-1] = (stl, piecel.rstrip(" \t\r\n"), brl, wsl)

    out: list[str] = []
    open_stack: list[tuple[str, str]] = []
    for stack, piece, _is_br, _is_ws in sliced:
        common = 0
        limit = min(len(open_stack), len(stack))
        while common < limit and open_stack[common] == stack[common]:
            common += 1
        while len(open_stack) > common:
            tag_name, _ = open_stack.pop()
            out.append(f"</{tag_name}>")
        while common < len(stack):
            item = stack[common]
            out.append(item[1])
            open_stack.append(item)
            common += 1
        out.append(piece)
    while open_stack:
        tag_name, _ = open_stack.pop()
        out.append(f"</{tag_name}>")
    return "".join(out)


def _split_inline_html_block(
    prefix_blocks: list[str],
    blk_open: str,
    blk_close: str,
    inner_html: str,
    wrap_open: str,
    wrap_close: str,
    width_pt: float,
    avail_height_pt: float,
) -> tuple[str, str]:
    tok = _InlineHTMLTokenizer()
    tok.feed(inner_html or "")
    tok.close()
    tokens = tok.tokens
    if not tokens:
        return "", f"{blk_open}{inner_html}{blk_close}" if (inner_html or "").strip() else ""

    prefix_joined = "".join(prefix_blocks)
    lo, hi, best = 0, len(tokens), 0
    while lo <= hi:
        mid = (lo + hi) // 2
        fit_inner = _render_inline_tokens(tokens[:mid], trim_end=True) if mid > 0 else ""
        if not fit_inner:
            if mid == 0:
                lo = mid + 1
                continue
            cand_html = f"{wrap_open}{prefix_joined}{wrap_close}"
        else:
            cand_html = f"{wrap_open}{prefix_joined}{blk_open}{fit_inner}{blk_close}{wrap_close}"
        if measure_html_height(cand_html, width_pt) <= avail_height_pt:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1

    fit_inner = _render_inline_tokens(tokens[:best], trim_end=True) if best > 0 else ""
    over_inner = _render_inline_tokens(tokens[best:], trim_start=True) if best < len(tokens) else ""
    fit_blk = f"{blk_open}{fit_inner}{blk_close}" if fit_inner else ""
    over_blk = f"{blk_open}{over_inner}{blk_close}" if over_inner else ""
    return fit_blk, over_blk


class _TagElementExtractor(HTMLParser):
    """Extract top-level balanced <target_tag>...</target_tag> elements even when nested."""

    def __init__(self, target_tag: str) -> None:
        super().__init__(convert_charrefs=False)
        self._target = target_tag.lower()
        self.items: list[str] = []
        self._depth = 0
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tl = tag.lower()
        raw = self.get_starttag_text() or f"<{tag}>"
        if self._depth == 0:
            if tl == self._target:
                self._depth = 1
                self._buf = [raw]
            return
        self._buf.append(raw)
        if tl == self._target and tl not in _VOID_HTML_TAGS:
            self._depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._depth > 0:
            self._buf.append(self.get_starttag_text() or f"<{tag}/>")

    def handle_endtag(self, tag: str) -> None:
        if self._depth == 0:
            return
        self._buf.append(f"</{tag}>")
        if tag.lower() == self._target:
            self._depth -= 1
            if self._depth == 0:
                self.items.append("".join(self._buf))
                self._buf = []

    def handle_data(self, data: str) -> None:
        if self._depth > 0:
            self._buf.append(data)

    def handle_entityref(self, name: str) -> None:
        if self._depth > 0:
            self._buf.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if self._depth > 0:
            self._buf.append(f"&#{name};")

    def close(self) -> None:
        super().close()
        if self._depth > 0 and self._buf:
            self._buf.append(f"</{self._target}>" * self._depth)
            self.items.append("".join(self._buf))
            self._buf = []
            self._depth = 0


def _extract_balanced_elements(html_str: str, tag_name: str) -> list[str]:
    ext = _TagElementExtractor(tag_name)
    ext.feed(html_str or "")
    ext.close()
    return ext.items


def _split_single_block_to_fit(
    prefix_blocks: list[str],
    block_html: str,
    wrap_open: str,
    wrap_close: str,
    width_pt: float,
    avail_height_pt: float,
) -> tuple[str, str]:
    list_m = re.match(r"^(<(ul|ol)\b[^>]*>)(.*)(</\2>)$", block_html.strip(), re.S | re.I)
    if list_m:
        list_open, _list_tag, list_inner, list_close = list_m.groups()
        li_items = _extract_balanced_elements(list_inner, "li")
        if li_items:
            fit_lis: list[str] = []
            for idx, li in enumerate(li_items):
                cand_list = f"{list_open}{''.join(fit_lis + [li])}{list_close}"
                cand_html = f"{wrap_open}{''.join(prefix_blocks)}{cand_list}{wrap_close}"
                if measure_html_height(cand_html, width_pt) <= avail_height_pt:
                    fit_lis.append(li)
                else:
                    li_m = re.match(r"^(<li\b[^>]*>)(.*)(</li>)$", li, re.S | re.I)
                    fit_li, over_li = ("", li)
                    if li_m and not re.search(r"<(?:ul|ol)\b", li_m.group(2), re.I):
                        fit_li, over_li = _split_inline_html_block(
                            [],
                            li_m.group(1),
                            li_m.group(3),
                            li_m.group(2),
                            f"{wrap_open}{''.join(prefix_blocks)}{list_open}{''.join(fit_lis)}",
                            f"{list_close}{wrap_close}",
                            width_pt,
                            avail_height_pt,
                        )
                    fit_all_lis = list(fit_lis) + ([fit_li] if fit_li else [])
                    fit_part = f"{list_open}{''.join(fit_all_lis)}{list_close}" if fit_all_lis else ""
                    over_lis = ([over_li] if over_li else []) + li_items[idx + 1 :]
                    over_part = f"{list_open}{''.join(over_lis)}{list_close}" if over_lis else ""
                    return fit_part, over_part
            return f"{list_open}{''.join(fit_lis)}{list_close}", ""

    tbl_m = re.match(r"^(<table\b[^>]*>)(.*)(</table>)$", block_html.strip(), re.S | re.I)
    if tbl_m:
        tbl_open, tbl_inner, tbl_close = tbl_m.groups()
        thead_m = re.search(r"<thead\b[^>]*>.*?</thead>", tbl_inner, re.S | re.I)
        thead_html = thead_m.group(0) if thead_m else ""
        body_src = tbl_inner.replace(thead_html, "") if thead_html else tbl_inner
        rows = _extract_balanced_elements(body_src, "tr")
        if rows:
            fit_rows: list[str] = []
            for idx, tr in enumerate(rows):
                cand_tbl = f"{tbl_open}{thead_html}<tbody>{''.join(fit_rows + [tr])}</tbody>{tbl_close}"
                cand_html = f"{wrap_open}{''.join(prefix_blocks)}{cand_tbl}{wrap_close}"
                if measure_html_height(cand_html, width_pt) <= avail_height_pt:
                    fit_rows.append(tr)
                else:
                    fit_part = (
                        f"{tbl_open}{thead_html}<tbody>{''.join(fit_rows)}</tbody>{tbl_close}"
                        if fit_rows
                        else ""
                    )
                    rem_rows = rows[idx:]
                    over_part = (
                        f"{tbl_open}{thead_html}<tbody>{''.join(rem_rows)}</tbody>{tbl_close}"
                        if rem_rows
                        else ""
                    )
                    return fit_part, over_part
            return f"{tbl_open}{thead_html}<tbody>{''.join(fit_rows)}</tbody>{tbl_close}", ""

    div_m = re.match(r"^(<div\b[^>]*>)(.*)(</div>)$", block_html.strip(), re.S | re.I)
    if div_m:
        sub_blocks = _parse_top_level_blocks(div_m.group(2))
        if len(sub_blocks) > 1:
            return _split_block_list_to_fit(
                sub_blocks,
                f"{wrap_open}{''.join(prefix_blocks)}{div_m.group(1)}",
                f"{div_m.group(3)}{wrap_close}",
                width_pt,
                avail_height_pt,
                outer_wrap_for_return=(div_m.group(1), div_m.group(3)),
            )
        return _split_inline_html_block(
            prefix_blocks, div_m.group(1), div_m.group(3), div_m.group(2), wrap_open, wrap_close, width_pt, avail_height_pt
        )

    blk_m = re.match(
        r"^(<(?:p|h[1-6]|blockquote|pre)\b[^>]*>)(.*)(</(?:p|h[1-6]|blockquote|pre)>)$",
        block_html.strip(),
        re.S | re.I,
    )
    if blk_m:
        return _split_inline_html_block(
            prefix_blocks, blk_m.group(1), blk_m.group(3), blk_m.group(2), wrap_open, wrap_close, width_pt, avail_height_pt
        )
    return _split_inline_html_block(
        prefix_blocks, "<p>", "</p>", block_html, wrap_open, wrap_close, width_pt, avail_height_pt
    )


def _split_block_list_to_fit(
    blocks: list[str],
    wrap_open: str,
    wrap_close: str,
    width_pt: float,
    avail_height_pt: float,
    outer_wrap_for_return: tuple[str, str] | None = None,
) -> tuple[str, str]:
    ret_open, ret_close = outer_wrap_for_return or (wrap_open, wrap_close)
    fitting_blocks: list[str] = []
    for idx, blk in enumerate(blocks):
        cand_html = f"{wrap_open}{''.join(fitting_blocks + [blk])}{wrap_close}"
        if measure_html_height(cand_html, width_pt) <= avail_height_pt:
            fitting_blocks.append(blk)
            continue
        fit_blk, over_blk = _split_single_block_to_fit(
            fitting_blocks, blk, wrap_open, wrap_close, width_pt, avail_height_pt
        )
        fit_parts = list(fitting_blocks)
        if fit_blk:
            fit_parts.append(fit_blk)
        over_parts: list[str] = []
        if over_blk:
            over_parts.append(over_blk)
        over_parts.extend(blocks[idx + 1 :])
        return (
            f"{ret_open}{''.join(fit_parts)}{ret_close}" if fit_parts else "",
            f"{ret_open}{''.join(over_parts)}{ret_close}" if over_parts else "",
        )
    return f"{ret_open}{''.join(fitting_blocks)}{ret_close}" if fitting_blocks else "", ""


def split_html_to_fit(
    clean_html: str,
    plain_text: str,
    width_pt: float,
    avail_height_pt: float,
    default_font: str,
    default_size_pt: float,
    default_color: str,
    line_height_ratio: float,
) -> tuple[str, str]:
    """Split HTML/text into (fitting_html, overflow_html) when content exceeds available height."""
    if avail_height_pt < default_size_pt * 1.1:
        return "", clean_html
    if clean_html and clean_html.strip() and measure_html_height(clean_html, width_pt) <= avail_height_pt:
        return clean_html, ""

    wrap_open, wrap_close, body_inner = _extract_outer_html_wrapper(
        clean_html, default_font, default_size_pt, default_color, line_height_ratio
    )
    blocks = _parse_top_level_blocks(body_inner)
    if blocks:
        return _split_block_list_to_fit(blocks, wrap_open, wrap_close, width_pt, avail_height_pt)

    p_fit, p_over = _split_plain_words(
        plain_text, width_pt, avail_height_pt, default_font, default_size_pt, default_color, line_height_ratio
    )
    return (
        f"{wrap_open}<p>{html_lib.escape(p_fit)}</p>{wrap_close}" if p_fit else "",
        f"{wrap_open}<p>{html_lib.escape(p_over)}</p>{wrap_close}" if p_over else "",
    )


def _split_plain_words(
    text: str,
    width_pt: float,
    avail_h: float,
    font: str,
    size_pt: float,
    color: str,
    line_ratio: float,
) -> tuple[str, str]:
    tokens = re.findall(r"\S+\s*|\s+", text or "")
    if not tokens:
        return "", ""
    lo, hi, best = 0, len(tokens), 0
    while lo <= hi:
        mid = (lo + hi) // 2
        cand_txt = "".join(tokens[:mid]).rstrip()
        cand_html = (
            f"<div style=\"font-family:'{html_lib.escape(font)}',sans-serif;"
            f'font-size:{size_pt:.1f}pt;color:{html_lib.escape(color)};'
            f'line-height:{line_ratio:.2f};"><p>{html_lib.escape(cand_txt)}</p></div>'
        )
        if not cand_txt or measure_html_height(cand_html, width_pt) <= avail_h:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    fit = "".join(tokens[:best]).strip()
    over = "".join(tokens[best:]).strip()
    return fit, over


def _detect_html_align(html_str: str, fallback: str = "left") -> str:
    """Detect explicit paragraph horizontal alignment from HTML/CSS attributes."""
    low = (html_str or "").lower()
    m = re.search(r"(?:text-align\s*:\s*|align\s*=\s*['\"]?)(center|right|justify|left)\b", low)
    return m.group(1) if m else fallback


@dataclass
class _PlacedFlowItem:
    kind: str  # "html" or "image"
    x0: float
    y0: float
    x1: float
    y1: float
    html: str = ""
    plain_text: str = ""
    font_family: str = "Liberation Sans"
    font_size: float = 12.0
    color_hex: str = "#000000"
    line_height_ratio: float = 1.25
    align: str = "left"
    image_bytes: bytes | None = None
    base_page_idx: int = -1
    base_block_id: str = ""
    base_rect: tuple[float, float, float, float] | None = None
    full_edit_html: str | None = None
    full_edit_text: str | None = None
    is_new_block: bool = False


def _transform_image_overlay(
    raw_bytes: bytes, rect: pymupdf.Rect, rot_deg: float, opacity: float
) -> tuple[bytes, pymupdf.Rect]:
    """Render arbitrary CW rotation and opacity for an image/signature overlay."""
    from PIL import Image

    im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    scale = min(4.0, max(2.0, 900.0 / max(rect.width, rect.height, 1.0)))
    tw = max(4, int(round(rect.width * scale)))
    th = max(4, int(round(rect.height * scale)))
    im = im.resize((tw, th), Image.Resampling.LANCZOS)
    if opacity < 0.999:
        r_ch, g_ch, b_ch, a_ch = im.split()
        a_ch = a_ch.point(lambda p: int(round(p * opacity)))
        im = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch))
    if abs(rot_deg) > 1e-3:
        im = im.rotate(-rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
    w_exp = im.width / scale
    h_exp = im.height / scale
    cx = (rect.x0 + rect.x1) / 2.0
    cy = (rect.y0 + rect.y1) / 2.0
    target_r = pymupdf.Rect(cx - w_exp / 2.0, cy - h_exp / 2.0, cx + w_exp / 2.0, cy + h_exp / 2.0)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue(), target_r


def _extract_image_png_bytes(doc: pymupdf.Document, page: pymupdf.Page, info: dict) -> bytes | None:
    """Convert an embedded PDF image placement into valid PNG bytes, flattening CMYK and applying SMask."""
    xref = int(info.get("xref") or 0)
    if xref > 0:
        try:
            pix = pymupdf.Pixmap(doc, xref)
            smask_xref = int(info.get("smask") or 0)
            if not smask_xref:
                kind, sval = doc.xref_get_key(xref, "SMask")
                if kind == "xref" and sval:
                    try:
                        smask_xref = int(sval.split()[0])
                    except (ValueError, IndexError):
                        pass
            if pix.colorspace is not None and pix.colorspace.n > 3:
                pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
            if smask_xref > 0:
                try:
                    mask = pymupdf.Pixmap(doc, smask_xref)
                    if mask.width == pix.width and mask.height == pix.height:
                        pix = pymupdf.Pixmap(pix, mask)
                except Exception:
                    pass
            raw_png = pix.tobytes("png")
            rot = int(page.rotation or 0) % 360
            if rot:
                from PIL import Image

                with Image.open(io.BytesIO(raw_png)) as im:
                    rotated = im.rotate(-rot, expand=True)
                    out_buf = io.BytesIO()
                    rotated.save(out_buf, format="PNG")
                    return out_buf.getvalue()
            return raw_png
        except Exception:
            pass
    bbox = info.get("bbox")
    if bbox:
        try:
            clip = pymupdf.Rect(bbox) & page.rect
            if not clip.is_empty and clip.width >= 4.0 and clip.height >= 4.0:
                return page.get_pixmap(clip=clip, dpi=150).tobytes("png")
        except Exception:
            pass
    return None


def create_blank_pdf_bytes(width: float = 595.28, height: float = 841.89) -> bytes:
    """Create a clean single-page blank PDF document (default A4 portrait)."""
    doc = pymupdf.open()
    try:
        doc.new_page(width=width, height=height)
        return doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()


def create_sample_pdf_bytes() -> bytes:
    """Generate a synthetic multi-page Linux sample PDF using fictional Indian names."""
    doc = pymupdf.open()
    try:
        p1 = doc.new_page(width=595.28, height=841.89)
        p1.insert_text(
            (44, 56),
            "Personal PDF Suite — Linux Edition",
            fontname="hebo",
            fontsize=20,
            color=(0.91, 0.18, 0.25),
        )
        p1.insert_text(
            (44, 86),
            "Project Kaveri Quarterly Review — Prepared by Priya Nair, Bharat Systems Lab",
            fontname="helv",
            fontsize=11,
            color=(0.3, 0.35, 0.42),
        )
        p1.insert_htmlbox(
            pymupdf.Rect(44, 112, 550, 260),
            "<p>Click any paragraph in <b>Edit &amp; Watermark</b> mode to modify text directly in place. "
            "Formatting such as <b>bold</b>, <i>italic</i>, <u>underline</u>, and "
            "<span style='color:#2563eb'>custom colors</span> is preserved as sharp vector text.</p>"
            "<p>Reviewed by <b>Aarav Sharma</b> and <b>Rohan Verma</b> for the Arch Linux release.</p>",
        )
        p1.insert_text(
            (44, 290),
            "Key Capabilities:",
            fontname="hebo",
            fontsize=14,
            color=(0.06, 0.09, 0.16),
        )
        p1.insert_htmlbox(
            pymupdf.Rect(44, 312, 550, 460),
            "<p>• Native Qt6 High-DPI Continuous Viewer with Search &amp; Bookmarks</p>"
            "<p>• Vector Redactions, Whiteout, AES-256 Encryption &amp; Signatures</p>"
            "<p>• Visual Page Organizer, Split, Merge, Watermarks &amp; Bates Numbering</p>",
        )

        p2 = doc.new_page(width=595.28, height=841.89)
        p2.insert_text(
            (44, 60),
            "Page 2 — Reflow & Multi-Page Workspace",
            fontname="hebo",
            fontsize=16,
            color=(0.06, 0.09, 0.16),
        )
        p2.insert_htmlbox(
            pymupdf.Rect(44, 92, 550, 220),
            "<p>Content overflowing from Page 1 cascades cleanly above this paragraph while keeping "
            "all margins, fonts, and vector crispness intact.</p>"
            "<p>Operations owner: <b>Ananya Iyer</b> (Nilgiri Operations Handbook).</p>",
        )

        doc.set_toc(
            [
                [1, "Overview — Project Kaveri", 1],
                [2, "Key Capabilities", 1],
                [1, "Reflow & Multi-Page Workspace", 2],
            ]
        )
        doc.set_metadata(
            {
                "title": "Personal PDF Suite — Linux Edition Sample",
                "author": "Priya Nair",
                "subject": "Project Kaveri Quarterly Review",
            }
        )
        return doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()


class PDFDocumentEngine:
    """Manages base PDF bytes, preview caching, rendering, search, TOC, links, forms, and snapshots."""

    def __init__(
        self,
        pdf_bytes: bytes | None = None,
        name: str = "document.pdf",
        file_path: str | None = None,
    ):
        self.base_pdf_bytes: bytes = pdf_bytes or b""
        self.name: str = name
        self.file_path: str | None = file_path
        self.needs_password: bool = False
        self._password: str | None = None
        self._encryption_perms: int | None = None

        # Non-destructive overlay state (all coordinates in PDF points)
        self.in_place_edits: dict[int, dict[str, TextEditOp]] = {}
        self.ink_strokes: dict[int, list[InkStroke]] = {}
        self.shapes: dict[int, list[ShapeItem]] = {}
        self.markups: dict[int, list[TextMarkup]] = {}
        self.sticky_notes: dict[int, list[StickyNote]] = {}
        self.text_boxes: dict[int, list[FloatingTextBox]] = {}
        self.stamps: dict[int, list[StampItem]] = {}
        self.whiteouts: dict[int, list[WhiteoutBox]] = {}
        self.redactions: dict[int, list[RedactionBox]] = {}
        self.custom_bookmarks: list[tuple[str, int]] = []
        self.form_values: dict[tuple[int, int], object] = {}
        self.bates_config: dict | None = None

        self._working_bytes_cache: bytes | None = None
        self._working_doc: pymupdf.Document | None = None
        self._text_blocks_cache: dict[int, list[TextBlock]] = {}
        self._preview_flow_blocks: dict[int, list[TextBlock]] = {}
        self._preview_bates_boxes: dict[int, tuple[str, tuple[float, float, float, float]]] = {}
        self._base_revision: int = 0
        self._edit_revision: int = 0
        self._modified_pages: set[int] = set()

        if self.base_pdf_bytes:
            self._open_base_check()

    def close(self) -> None:
        """Close cached preview document handle if open."""
        if self._working_doc is not None:
            self._working_doc.close()
            self._working_doc = None

    def _lift_bates_from_doc(self, doc: pymupdf.Document) -> bool:
        """Extract saved PersonalPDF Bates layer into self.bates_config so base stays Bates-free."""
        extracted = strip_bates_from_doc(doc)
        if extracted is not None:
            self.bates_config = extracted
            return True
        return False

    def _lift_sticky_notes_from_doc(self, doc: pymupdf.Document) -> bool:
        """Lift native PDF Text annotations into editable StickyNote overlays cleanly."""
        lifted_any = False
        for pno, page in enumerate(doc):
            rot_m = page.rotation_matrix if (page.rotation % 360) else None
            for annot in list(page.annots() or []):
                if not annot.type or annot.type[0] != pymupdf.PDF_ANNOT_TEXT:
                    continue
                r = annot.rect * rot_m if rot_m is not None else annot.rect
                info = annot.info or {}
                colors = annot.colors or {}
                rgb = colors.get("stroke") or colors.get("fill")
                if isinstance(rgb, (list, tuple)) and len(rgb) >= 3:
                    hex_col = (
                        f"#{max(0, min(255, int(round(float(rgb[0]) * 255)))):02x}"
                        f"{max(0, min(255, int(round(float(rgb[1]) * 255)))):02x}"
                        f"{max(0, min(255, int(round(float(rgb[2]) * 255)))):02x}"
                    )
                else:
                    hex_col = "#facc15"
                note = StickyNote(
                    page_idx=pno,
                    x=float(r.x0),
                    y=float(r.y0),
                    text=str(info.get("content") or ""),
                    author=str(info.get("title") or "Author"),
                    color_hex=hex_col,
                    locked=bool(annot.flags & pymupdf.PDF_ANNOT_IS_LOCKED),
                )
                self.sticky_notes.setdefault(pno, []).append(note)
                page.delete_annot(annot)
                lifted_any = True
        return lifted_any

    def _open_base_check(self) -> None:
        doc = pymupdf.open(stream=self.base_pdf_bytes, filetype="pdf")
        try:
            if not doc.is_pdf:
                raise ValueError("The selected file is not a valid PDF document.")
            self.needs_password = bool(doc.needs_pass)
            if not self.needs_password:
                changed = self._lift_bates_from_doc(doc)
                changed = self._lift_sticky_notes_from_doc(doc) or changed
                if changed:
                    self.base_pdf_bytes = doc.tobytes(deflate=True, garbage=3)
        finally:
            doc.close()

    def authenticate(self, password: str) -> bool:
        """Unlock a password-protected document into decrypted in-memory bytes."""
        doc = pymupdf.open(stream=self.base_pdf_bytes, filetype="pdf")
        try:
            if not doc.is_pdf:
                return False
            if not doc.needs_pass:
                self.needs_password = False
                return True
            ok = bool(doc.authenticate(password))
            if ok:
                pt, pv = doc.xref_get_key(-1, "Encrypt/P")
                self._encryption_perms = int(pv) if pt == "int" else int(doc.permissions)
                self._lift_bates_from_doc(doc)
                self._lift_sticky_notes_from_doc(doc)
                self.base_pdf_bytes = doc.tobytes(deflate=True, garbage=3)
                self._password = password
                self.needs_password = False
                self._base_revision += 1
                self.invalidate_cache()
            return ok
        finally:
            doc.close()

    def invalidate_cache(self) -> None:
        self._working_bytes_cache = None
        self.close()
        self._text_blocks_cache.clear()
        self._preview_flow_blocks.clear()
        self._preview_bates_boxes.clear()
        self._modified_pages.clear()
        self._edit_revision += 1

    def set_bates_config(self, cfg: dict | None) -> None:
        """Set or remove non-destructive document Bates numbering configuration."""
        self.bates_config = normalize_bates_config(cfg)
        self._base_revision += 1
        self.invalidate_cache()

    def export_snapshot(self) -> dict:
        """Capture base PDF bytes and all pending edits/annotations for undo/redo."""
        return {
            "base_pdf_bytes": self.base_pdf_bytes,
            "in_place_edits": copy.deepcopy(self.in_place_edits),
            "ink_strokes": copy.deepcopy(self.ink_strokes),
            "shapes": copy.deepcopy(self.shapes),
            "markups": copy.deepcopy(self.markups),
            "sticky_notes": copy.deepcopy(self.sticky_notes),
            "text_boxes": copy.deepcopy(self.text_boxes),
            "stamps": copy.deepcopy(self.stamps),
            "whiteouts": copy.deepcopy(self.whiteouts),
            "redactions": copy.deepcopy(self.redactions),
            "custom_bookmarks": list(self.custom_bookmarks),
            "form_values": dict(self.form_values),
            "bates_config": copy.deepcopy(self.bates_config),
            "_password": self._password,
            "_encryption_perms": self._encryption_perms,
        }

    def restore_snapshot(self, snap: dict) -> None:
        """Restore engine state from a previously exported snapshot."""
        self.base_pdf_bytes = snap["base_pdf_bytes"]
        self.in_place_edits = copy.deepcopy(snap["in_place_edits"])
        self.ink_strokes = copy.deepcopy(snap["ink_strokes"])
        self.shapes = copy.deepcopy(snap["shapes"])
        self.markups = copy.deepcopy(snap["markups"])
        self.sticky_notes = copy.deepcopy(snap["sticky_notes"])
        self.text_boxes = copy.deepcopy(snap["text_boxes"])
        self.stamps = copy.deepcopy(snap["stamps"])
        self.whiteouts = copy.deepcopy(snap["whiteouts"])
        self.redactions = copy.deepcopy(snap["redactions"])
        self.custom_bookmarks = list(snap["custom_bookmarks"])
        self.form_values = dict(snap["form_values"])
        self.bates_config = copy.deepcopy(snap.get("bates_config"))
        self._password = snap.get("_password")
        self._encryption_perms = snap.get("_encryption_perms")
        self.needs_password = False
        self._base_revision += 1
        self.invalidate_cache()

    def get_page_render_revision(self, page_idx: int) -> int:
        """Return page render revision combining base snapshots and page-level edits."""
        has_text_edits = any(v for v in self.in_place_edits.values())
        if not has_text_edits and not self.form_values:
            return self._base_revision * 1_000_000
        self._get_preview_doc()
        edit_rev = self._edit_revision if page_idx in self._modified_pages else 0
        return self._base_revision * 1_000_000 + edit_rev

    def has_pending_edits_or_annotations(self) -> bool:
        return any(
            [
                any(v for v in self.in_place_edits.values()),
                any(v for v in self.ink_strokes.values()),
                any(v for v in self.shapes.values()),
                any(v for v in self.markups.values()),
                any(v for v in self.sticky_notes.values()),
                any(v for v in self.text_boxes.values()),
                any(v for v in self.stamps.values()),
                any(v for v in self.whiteouts.values()),
                any(v for v in self.redactions.values()),
                bool(self.custom_bookmarks),
                bool(self.form_values),
                bool(self.bates_config),
            ]
        )

    def _apply_form_values_to_doc(self, doc: pymupdf.Document) -> None:
        if not self.form_values:
            return
        by_page: dict[int, list[tuple[int, object]]] = {}
        for (p_idx, w_idx), val in self.form_values.items():
            by_page.setdefault(p_idx, []).append((w_idx, val))
        for p_idx, updates in by_page.items():
            if not (0 <= p_idx < len(doc)):
                continue
            page = doc[p_idx]
            widgets = list(page.widgets())
            for w_idx, val in updates:
                if 0 <= w_idx < len(widgets):
                    w = widgets[w_idx]
                    w.field_value = val
                    w.update()
                    self._modified_pages.add(p_idx)

    def build_bytes_with_text_edits(self, src_bytes: bytes) -> bytes:
        """Build PDF bytes with committed in-place text edits and reflow (lands in LNX-004)."""
        raise NotImplementedError("Vector in-place text editing and reflow land in LNX-004.")

    def _get_preview_doc(self) -> pymupdf.Document:
        if self._working_doc is not None:
            return self._working_doc
        if any(v for v in self.in_place_edits.values()):
            self._working_bytes_cache = self.build_bytes_with_text_edits(self.base_pdf_bytes)
        else:
            self._working_bytes_cache = self.base_pdf_bytes
        doc = pymupdf.open(stream=self._working_bytes_cache, filetype="pdf")
        if self.form_values:
            self._apply_form_values_to_doc(doc)
        if self.bates_config:
            self._preview_bates_boxes = apply_bates_to_doc(doc, **self.bates_config)
        self._working_doc = doc
        return self._working_doc

    def get_base_doc(self) -> pymupdf.Document:
        """Open and return a fresh MuPDF handle over base_pdf_bytes (caller must close)."""
        return pymupdf.open(stream=self.base_pdf_bytes, filetype="pdf")

    @property
    def page_count(self) -> int:
        if not self.base_pdf_bytes or self.needs_password:
            return 0
        return len(self._get_preview_doc())

    def get_page_size(self, page_idx: int) -> tuple[float, float]:
        doc = self._get_preview_doc()
        p = doc[max(0, min(page_idx, len(doc) - 1))]
        return float(p.rect.width), float(p.rect.height)

    def render_page_rgb(
        self, page_idx: int, zoom: float = 1.0, rotation: int = 0
    ) -> tuple[bytes, int, int, int]:
        """Render page composited onto solid white paper (RGB888)."""
        doc = self._get_preview_doc()
        page = doc[max(0, min(page_idx, len(doc) - 1))]
        mat = pymupdf.Matrix(zoom, zoom).prerotate(rotation % 360)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        return pix.samples, pix.width, pix.height, pix.stride

    def render_page_rgba(
        self, page_idx: int, zoom: float = 1.0, rotation: int = 0
    ) -> tuple[bytes, int, int]:
        doc = self._get_preview_doc()
        page = doc[max(0, min(page_idx, len(doc) - 1))]
        mat = pymupdf.Matrix(zoom, zoom).prerotate(rotation % 360)
        pix = page.get_pixmap(matrix=mat, alpha=True)
        return pix.samples, pix.width, pix.height

    def render_thumbnail_rgb(
        self, page_idx: int, max_width: int = 150, rotation: int = 0
    ) -> tuple[bytes, int, int, int]:
        doc = self._get_preview_doc()
        page = doc[max(0, min(page_idx, len(doc) - 1))]
        rot = rotation % 360
        disp_w = page.rect.height if rot in (90, 270) else page.rect.width
        zoom = max_width / max(1.0, disp_w)
        mat = pymupdf.Matrix(zoom, zoom).prerotate(rot)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        return pix.samples, pix.width, pix.height, pix.stride

    def render_thumbnail_rgba(self, page_idx: int, max_width: int = 150) -> tuple[bytes, int, int]:
        doc = self._get_preview_doc()
        page = doc[max(0, min(page_idx, len(doc) - 1))]
        zoom = max_width / max(1.0, page.rect.width)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=True)
        return pix.samples, pix.width, pix.height

    def get_toc(self) -> list[tuple[int, str, int]]:
        """Return outline entries as (level, title, zero_based_page_idx), clamped to doc bounds."""
        if not self.base_pdf_bytes or self.needs_password:
            return []
        doc = self._get_preview_doc()
        raw_toc = doc.get_toc(simple=True) or []
        max_idx = max(0, len(doc) - 1)
        return [(lvl, title, min(max(0, pno - 1), max_idx)) for lvl, title, pno in raw_toc]

    @staticmethod
    def _find_healed_line_hits(
        page: pymupdf.Page,
        pat: re.Pattern[str],
    ) -> list[tuple[float, float, float, float]]:
        """Find matches in healed reading-order lines to catch broken-CMap ligatures."""
        words = page.get_text("words") or []
        if not words:
            return []

        lines_by_key: dict[tuple[int, int], list[tuple]] = {}
        for w in words:
            lines_by_key.setdefault((int(w[5]), int(w[6])), []).append(w)

        found: list[tuple[float, float, float, float]] = []
        for _key, wlist in lines_by_key.items():
            wlist.sort(key=lambda w: (int(w[7]), float(w[0])))
            parts: list[str] = []
            spans: list[tuple[int, int, tuple[float, float, float, float]]] = []
            pos = 0
            for w in wlist:
                hw = heal_pdf_text(str(w[4]))
                if not hw:
                    continue
                if parts:
                    parts.append(" ")
                    pos += 1
                end = pos + len(hw)
                parts.append(hw)
                spans.append((pos, end, (float(w[0]), float(w[1]), float(w[2]), float(w[3]))))
                pos = end
            if not spans:
                continue
            line_txt = "".join(parts)
            for m in pat.finditer(line_txt):
                ms, me = m.start(), m.end()
                if me <= ms:
                    continue
                bx0 = by0 = float("inf")
                bx1 = by1 = float("-inf")
                for cs, ce, (wx0, wy0, wx1, wy1) in spans:
                    if ce <= ms or cs >= me:
                        continue
                    wlen = max(1, ce - cs)
                    sub_s = max(0, ms - cs)
                    sub_e = min(wlen, me - cs)
                    ww = max(1.0, wx1 - wx0)
                    sx0 = wx0 + ww * (sub_s / wlen)
                    sx1 = wx0 + ww * (sub_e / wlen)
                    bx0 = min(bx0, sx0)
                    by0 = min(by0, wy0)
                    bx1 = max(bx1, sx1)
                    by1 = max(by1, wy1)
                if bx0 < bx1 and by0 < by1:
                    found.append((bx0, by0, bx1, by1))
        return found

    def search_text(
        self,
        query: str,
        case_sensitive: bool = False,
        whole_word: bool = False,
    ) -> list[SearchHit]:
        """Find all matching occurrences across all pages, including ligature-healed text."""
        q = (query or "").strip()
        if not q or not self.base_pdf_bytes or self.needs_password:
            return []
        doc = self._get_preview_doc()
        case_pat = re.compile(re.escape(q)) if case_sensitive else None
        word_pat = (
            compile_text_pattern(q, case_sensitive=case_sensitive, whole_word=True)
            if whole_word
            else None
        )
        line_pat = compile_text_pattern(q, case_sensitive=case_sensitive, whole_word=whole_word)
        q_has_space = any(ch.isspace() for ch in q)
        hits: list[SearchHit] = []
        for pno, page in enumerate(doc):
            words = page.get_text("words") or [] if (case_sensitive or whole_word) else []
            rot_m = page.rotation_matrix if (page.rotation % 360) else None
            page_rects: list[pymupdf.Rect] = []
            for r in page.search_for(q):
                if case_pat is not None:
                    box = pymupdf.Rect(r.x0 - 1.5, r.y0 - 1.5, r.x1 + 1.5, r.y1 + 1.5)
                    box_txt = re.sub(r"\s+", " ", heal_pdf_text(page.get_textbox(box) or ""))
                    if not case_pat.search(box_txt):
                        continue
                if word_pat is not None:
                    ry_pad = min(2.0, max(0.2, (r.y1 - r.y0) * 0.15))
                    r_inner = pymupdf.Rect(
                        r.x0 + 0.2,
                        r.y0 + ry_pad,
                        max(r.x0 + 0.4, r.x1 - 0.2),
                        max(r.y0 + ry_pad + 0.2, r.y1 - ry_pad),
                    )
                    w_hits = [
                        heal_pdf_text(str(w[4]))
                        for w in words
                        if pymupdf.Rect(w[:4]).intersects(r_inner)
                    ]
                    joined_w = " ".join(w_hits)
                    if w_hits and not word_pat.search(joined_w):
                        if not q_has_space:
                            continue
                        first_tok = q.split()[0]
                        last_tok = q.split()[-1]
                        if not (
                            re.search(
                                rf"(?<!\w){re.escape(first_tok)}$",
                                joined_w,
                                0 if case_sensitive else re.IGNORECASE,
                            )
                            or re.search(
                                rf"^{re.escape(last_tok)}(?!\w)",
                                joined_w,
                                0 if case_sensitive else re.IGNORECASE,
                            )
                        ):
                            continue
                page_rects.append(pymupdf.Rect(r))

            for cand_tuple in self._find_healed_line_hits(page, line_pat):
                cand = pymupdf.Rect(cand_tuple)
                if any(
                    not (ex & cand).is_empty
                    and (ex & cand).get_area() / max(1e-3, min(ex.get_area(), cand.get_area())) >= 0.35
                    for ex in page_rects
                ):
                    continue
                page_rects.append(cand)

            if rot_m is not None:
                page_rects = [pymupdf.Rect(r) * rot_m for r in page_rects]
            page_rects.sort(key=lambda r: (round(r.y0 / 4.0), r.x0))
            for r in page_rects:
                hits.append(SearchHit(page_idx=pno, rect=(r.x0, r.y0, r.x1, r.y1), snippet=q))
        return hits

    def get_page_links(self, page_idx: int) -> list[dict]:
        """Return MuPDF hyperlink descriptors on page_idx."""
        if not self.base_pdf_bytes or self.needs_password:
            return []
        doc = self._get_preview_doc()
        if not (0 <= page_idx < len(doc)):
            return []
        return list(doc[page_idx].get_links() or [])

    def find_link_at(self, page_idx: int, pt_x: float, pt_y: float) -> dict | None:
        """Return the PDF link containing (pt_x, pt_y) in PDF points, if any."""
        pt = pymupdf.Point(pt_x, pt_y)
        for lnk in self.get_page_links(page_idx):
            rect = lnk.get("from")
            if rect is not None and pymupdf.Rect(rect).contains(pt):
                return lnk
        return None

    def get_form_widgets(self, page_idx: int) -> list[dict]:
        """Return interactive AcroForm widget descriptors for page_idx."""
        if not self.base_pdf_bytes or self.needs_password:
            return []
        doc = self._get_preview_doc()
        if not (0 <= page_idx < len(doc)):
            return []
        page = doc[page_idx]
        rot_m = page.rotation_matrix if (page.rotation % 360) else None
        out: list[dict] = []
        for idx, w in enumerate(page.widgets()):
            r = w.rect * rot_m if rot_m is not None else w.rect
            try:
                on_state = w.on_state()
            except Exception:
                on_state = None
            out.append(
                {
                    "idx": idx,
                    "rect": (float(r.x0), float(r.y0), float(r.x1), float(r.y1)),
                    "field_type": int(w.field_type),
                    "field_name": w.field_name or f"field_{idx}",
                    "value": w.field_value,
                    "on_state": on_state,
                    "choices": list(w.choice_values or []),
                    "field_flags": int(w.field_flags),
                    "is_readonly": bool(w.field_flags & pymupdf.PDF_FIELD_IS_READ_ONLY),
                }
            )
        return out

    def find_form_widget_at(self, page_idx: int, pt_x: float, pt_y: float) -> dict | None:
        """Locate the interactive form widget containing (pt_x, pt_y) in PDF points."""
        pt = pymupdf.Point(pt_x, pt_y)
        for w in self.get_form_widgets(page_idx):
            if pymupdf.Rect(w["rect"]).contains(pt):
                return w
        return None

    def set_form_value(self, page_idx: int, widget_idx: int, value: object) -> None:
        key = (page_idx, widget_idx)
        self.form_values.pop(key, None)
        self.form_values[key] = value
        self.invalidate_cache()

    def remove_form_value(self, page_idx: int, widget_idx: int) -> None:
        self.form_values.pop((page_idx, widget_idx), None)
        self.invalidate_cache()
