"""Linux fontconfig discovery, Windows-font alias mapping, and MuPDF CSS font archives."""

from __future__ import annotations

import html as html_lib
import os
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

import pymupdf

LINUX_FONT_DIRS: tuple[str, ...] = (
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    os.path.expanduser("~/.local/share/fonts"),
    os.path.expanduser("~/.fonts"),
)

# Curated open-source font families and common Linux font filenames (regular, bold, italic, bold_italic)
FONT_CATALOG: dict[str, tuple[str, str, str, str]] = {
    "Liberation Sans": (
        "LiberationSans-Regular.ttf",
        "LiberationSans-Bold.ttf",
        "LiberationSans-Italic.ttf",
        "LiberationSans-BoldItalic.ttf",
    ),
    "Liberation Serif": (
        "LiberationSerif-Regular.ttf",
        "LiberationSerif-Bold.ttf",
        "LiberationSerif-Italic.ttf",
        "LiberationSerif-BoldItalic.ttf",
    ),
    "Liberation Mono": (
        "LiberationMono-Regular.ttf",
        "LiberationMono-Bold.ttf",
        "LiberationMono-Italic.ttf",
        "LiberationMono-BoldItalic.ttf",
    ),
    "DejaVu Sans": (
        "DejaVuSans.ttf",
        "DejaVuSans-Bold.ttf",
        "DejaVuSans-Oblique.ttf",
        "DejaVuSans-BoldOblique.ttf",
    ),
    "DejaVu Serif": (
        "DejaVuSerif.ttf",
        "DejaVuSerif-Bold.ttf",
        "DejaVuSerif-Italic.ttf",
        "DejaVuSerif-BoldItalic.ttf",
    ),
    "DejaVu Sans Mono": (
        "DejaVuSansMono.ttf",
        "DejaVuSansMono-Bold.ttf",
        "DejaVuSansMono-Oblique.ttf",
        "DejaVuSansMono-BoldOblique.ttf",
    ),
    "Noto Sans": (
        "NotoSans-Regular.ttf",
        "NotoSans-Bold.ttf",
        "NotoSans-Italic.ttf",
        "NotoSans-BoldItalic.ttf",
    ),
    "Noto Serif": (
        "NotoSerif-Regular.ttf",
        "NotoSerif-Bold.ttf",
        "NotoSerif-Italic.ttf",
        "NotoSerif-BoldItalic.ttf",
    ),
    "Noto Sans Mono": (
        "NotoSansMono-Regular.ttf",
        "NotoSansMono-Bold.ttf",
        "NotoSansMono-Regular.ttf",
        "NotoSansMono-Bold.ttf",
    ),
    "Carlito": (
        "Carlito-Regular.ttf",
        "Carlito-Bold.ttf",
        "Carlito-Italic.ttf",
        "Carlito-BoldItalic.ttf",
    ),
    "Caladea": (
        "Caladea-Regular.ttf",
        "Caladea-Bold.ttf",
        "Caladea-Italic.ttf",
        "Caladea-BoldItalic.ttf",
    ),
}

_EXCLUDED_UI_FAMILIES: frozenset[str] = frozenset(
    {
        "noto color emoji",
        "noto emoji",
        "twemoji",
        "symbola",
        "opensymbol",
        "dingbats",
        "standard symbols ps",
        "standard symbols l",
        "webdings",
        "wingdings",
        "font awesome",
        "weather icons",
    }
)

_FONT_EXTS: tuple[str, ...] = (".ttf", ".otf", ".ttc")

# Ordered alias rules mapping proprietary/PDF font names to Linux open-source equivalents
_FONT_ALIASES: list[tuple[re.Pattern[str], tuple[str, ...]]] = [
    (
        re.compile(r"calibri|carlito", re.I),
        ("Carlito", "Liberation Sans", "Noto Sans", "DejaVu Sans"),
    ),
    (
        re.compile(r"cambria|caladea", re.I),
        ("Caladea", "Liberation Serif", "Noto Serif", "DejaVu Serif"),
    ),
    (
        re.compile(r"consolas|cascadia|fira\s*(?:code|mono)|jetbrains|source\s*code|inconsolata|hack|menlo|monaco|sf\s*mono|liberation\s*mono|dejavu.*mono|cousine|cmtt|courier|mono", re.I),
        ("Liberation Mono", "DejaVu Sans Mono", "Noto Sans Mono"),
    ),
    (
        re.compile(r"times|georgia|garamond|palatino|book\s*antiqua|bookman|century\s*schoolbook|constantia|merriweather|pt\s*serif|source\s*serif|liberation\s*serif|dejavu\s*serif|noto\s*serif|charter|tinos|serif(?<!sans-serif)", re.I),
        ("Liberation Serif", "Noto Serif", "DejaVu Serif", "Caladea"),
    ),
    (
        re.compile(r"arial|helvetica|segoe|roboto|open\s*sans|lato|inter|noto\s*sans|source\s*sans|ubuntu|aptos|verdana|tahoma|trebuchet|candara|corbel|sans", re.I),
        ("Liberation Sans", "Noto Sans", "DejaVu Sans", "Carlito"),
    ),
]


def _style_tokens(style_text: str) -> set[str]:
    return {tok for tok in re.split(r"[,\s]+", (style_text or "").lower()) if tok}


def _classify_style_slot(style_text: str) -> int:
    toks = _style_tokens(style_text)
    is_bold = any(tok in toks or tok in (style_text or "").lower() for tok in ("bold", "semibold", "demibold", "heavy", "black"))
    is_italic = any(tok in toks or tok in (style_text or "").lower() for tok in ("italic", "oblique", "slanted"))
    if is_bold and is_italic:
        return 3
    if is_bold:
        return 1
    if is_italic:
        return 2
    return 0


def _style_variant_rank(style_text: str, slot: int) -> int:
    """Lower is better; avoids picking Thin/Light/Medium faces as the regular/bold/italic slot."""
    toks = _style_tokens(style_text)
    st = (style_text or "").lower()
    weak = bool(toks & {"thin", "extralight", "ultralight", "hairline"})
    light = bool(toks & {"light", "semilight"})
    medium = bool(toks & {"medium"})
    semibold = bool(toks & {"semibold", "demibold", "demi"})
    heavy = bool(toks & {"heavy", "black", "extrabold", "ultrabold"})
    if slot in (0, 2):
        if weak:
            return 5
        if light:
            return 4
        if medium:
            return 3
        if "regular" in toks or "normal" in toks or "book" in toks or "roman" in toks:
            return 0
        return 2 if slot == 0 else 1
    if slot == 1:
        if weak:
            return 5
        if light:
            return 4
        if heavy:
            return 3
        if semibold:
            return 2
        if "bold" in toks or "bold" in st:
            return 0 if toks == {"bold"} else 1
        return 2
    if slot == 3:
        if weak:
            return 5
        if light:
            return 4
        if heavy:
            return 3
        if semibold:
            return 2
        if "italic" in toks and "bold" in toks:
            return 0
        if "oblique" in toks and "bold" in toks:
            return 1
        return 2
    return 2


def _discover_fontconfig_fonts() -> dict[str, tuple[str, str, str, str]]:
    """Discover installed TrueType/OpenType/TTC fonts via fontconfig's fc-list."""
    fc_list = shutil.which("fc-list")
    if not fc_list:
        return {}
    try:
        proc = subprocess.run(
            [fc_list, ":", "file", "family", "style"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if proc.returncode != 0 or not proc.stdout:
        return {}

    buckets: dict[str, list[str | None]] = {}
    ranks: dict[tuple[str, int], int] = {}
    for raw_line in proc.stdout.splitlines():
        line = raw_line.strip()
        if not line or ":" not in line:
            continue
        parts = line.split(":", 2)
        if len(parts) < 2:
            continue
        fpath = parts[0].strip()
        if not fpath.lower().endswith(_FONT_EXTS) or not os.path.isfile(fpath):
            continue
        families_raw = parts[1].strip()
        style_raw = parts[2].replace("style=", "").strip() if len(parts) >= 3 else ""
        slot = _classify_style_slot(style_raw)
        rank = _style_variant_rank(style_raw, slot)
        for fam in families_raw.split(","):
            fam_clean = fam.strip()
            if not fam_clean or fam_clean.lower() in _EXCLUDED_UI_FAMILIES:
                continue
            arr = buckets.setdefault(fam_clean, [None, None, None, None])
            key = (fam_clean, slot)
            if arr[slot] is None or rank < ranks.get(key, 99):
                arr[slot] = fpath
                ranks[key] = rank

    return _finalize_buckets(buckets)


def _discover_dir_fonts() -> dict[str, tuple[str, str, str, str]]:
    """Lightweight fallback scan of standard Linux font directories when fc-list is absent."""
    by_filename: dict[str, str] = {}
    for base in LINUX_FONT_DIRS:
        if not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base):
            for fname in files:
                if fname.lower().endswith(_FONT_EXTS):
                    by_filename.setdefault(fname, os.path.join(root, fname))

    if not by_filename:
        return {}

    discovered: dict[str, tuple[str, str, str, str]] = {}
    for fam, variants in FONT_CATALOG.items():
        resolved = [by_filename.get(name) for name in variants]
        base_path = next((p for p in resolved if p), None)
        if not base_path:
            continue
        r_f = resolved[0] or base_path
        b_f = resolved[1] or r_f
        i_f = resolved[2] or r_f
        bi_f = resolved[3] or b_f
        discovered[fam] = (r_f, b_f, i_f, bi_f)
    return discovered


def _finalize_buckets(buckets: dict[str, list[str | None]]) -> dict[str, tuple[str, str, str, str]]:
    discovered: dict[str, tuple[str, str, str, str]] = {}
    for fam, (reg, bold, ital, bi) in buckets.items():
        base = reg or bold or ital or bi
        if not base:
            continue
        r_f = reg or base
        b_f = bold or r_f
        i_f = ital or r_f
        bi_f = bi or bold or ital or r_f
        discovered[fam] = (r_f, b_f, i_f, bi_f)
    return discovered


def discover_font_families(*, allow_fontconfig: bool = True) -> dict[str, tuple[str, str, str, str]]:
    """Discover system fonts, falling back to directory scan and finally the built-in catalog.

    ``allow_fontconfig=False`` is a deterministic test/CI override for environments where
    ``fc-list`` is absent or unreliable.
    """
    merged = _discover_fontconfig_fonts() if allow_fontconfig else {}
    if not merged:
        merged = _discover_dir_fonts()
    if not merged:
        return dict(FONT_CATALOG)
    return merged


@lru_cache(maxsize=1)
def _all_font_families() -> dict[str, tuple[str, str, str, str]]:
    """Return map of discovered system fonts, falling back to the open-source catalog names."""
    return discover_font_families()


def clear_font_cache() -> None:
    """Clear cached font discovery and archive results (useful in tests)."""
    _all_font_families.cache_clear()
    _norm_family_index.cache_clear()
    _read_font_bytes.cache_clear()
    _build_css_and_archive.cache_clear()
    get_font_archive.cache_clear()
    build_mupdf_font_css.cache_clear()


@lru_cache(maxsize=1)
def _norm_family_index() -> dict[str, str]:
    catalog = _all_font_families()
    idx: dict[str, str] = {}
    for fam in catalog:
        norm = re.sub(r"[^a-z0-9]", "", fam.lower())
        if norm:
            idx[norm] = fam
    return idx


def _norm_pdf_lookup_key(name: str) -> str:
    cleaned = re.sub(
        r"[-_,]?(?:bolditalic|boldoblique|semibolditalic|semibold|demibold|demi|heavy|black|bold|italic|oblique|inclined|slanted|regular|roman|medium|light|psmt|mt|ps)+$",
        "",
        name,
        flags=re.I,
    )
    return re.sub(r"[^a-z0-9]", "", cleaned.lower())


def _pick_installed(*candidates: str) -> str:
    catalog = _all_font_families()
    for fam in candidates:
        if fam in catalog:
            return fam
    return next(iter(catalog), "Liberation Sans")


def available_ui_fonts() -> list[str]:
    """Return sorted font families available for editing and PDF creation."""
    return sorted(_all_font_families().keys(), key=str.casefold)


def find_font_file(candidates: tuple[str, ...]) -> str | None:
    """Return the first existing font file path matching any candidate family or filename."""
    catalog = _all_font_families()
    for cand in candidates:
        if os.path.isabs(cand) and os.path.isfile(cand):
            return cand
        if cand in catalog:
            path = catalog[cand][0]
            if os.path.isfile(path):
                return path
        cand_low = cand.lower()
        for fam, paths in catalog.items():
            if fam.lower() == cand_low and os.path.isfile(paths[0]):
                return paths[0]
            for p in paths:
                if os.path.basename(p).lower() == cand_low and os.path.isfile(p):
                    return p
    return None


def resolve_pdf_font_name(raw_font_name: str, flags: int = 0) -> tuple[str, bool, bool]:
    """Normalize a PDF font name (and optional MuPDF span flags) into (ui_family, is_bold, is_italic)."""
    name = raw_font_name.strip() if isinstance(raw_font_name, str) else ""
    safe_flags = 0 if isinstance(flags, bool) or not isinstance(flags, int) else flags
    name = re.sub(r"^[A-Z]{6}\+", "", name)
    is_bold = bool(safe_flags & 16) or bool(
        re.search(r"(bold|heavy|semibold|demibold|\bBd\b|MT-Bold|cmbx)", name, re.I)
    )
    is_italic = bool(safe_flags & 2) or bool(
        re.search(r"(italic|oblique|\bIt\b|inclined|slanted|cmti)", name, re.I)
    )

    norm_idx = _norm_family_index()
    full_norm = re.sub(r"[^a-z0-9]", "", name.lower())
    lookup_norm = _norm_pdf_lookup_key(name)
    for probe in (full_norm, lookup_norm):
        if probe and probe in norm_idx:
            return norm_idx[probe], is_bold, is_italic

    if not is_bold and re.search(r"(black|demi)", name, re.I):
        is_bold = True

    for pattern, candidates in _FONT_ALIASES:
        if pattern.search(name):
            return _pick_installed(*candidates), is_bold, is_italic

    if safe_flags & 8:
        return _pick_installed("Liberation Mono", "DejaVu Sans Mono", "Noto Sans Mono"), is_bold, is_italic
    if safe_flags & 4:
        return _pick_installed("Liberation Serif", "Noto Serif", "DejaVu Serif"), is_bold, is_italic
    return _pick_installed("Liberation Sans", "Noto Sans", "DejaVu Sans"), is_bold, is_italic


@lru_cache(maxsize=128)
def _read_font_bytes(file_ref: str) -> bytes | None:
    if not file_ref or not os.path.isfile(file_ref):
        return None
    try:
        return Path(file_ref).read_bytes()
    except OSError:
        return None


_COLLISION_UNICODE_REMAP: dict[int, int] = {
    0xFD3E: 0x0028,  # (
    0xFD3F: 0x0029,  # )
    0x00A0: 0x0020,  # NBSP -> ASCII space
    0x00AD: 0x002D,  # soft hyphen -> -
    0x2010: 0x002D,  # Unicode hyphen -> -
    0x2011: 0x002D,  # non-breaking hyphen -> -
}


def collect_tounicode_xrefs(doc: pymupdf.Document) -> set[int]:
    """Return the set of existing ToUnicode stream xrefs currently present in doc."""
    xrefs: set[int] = set()
    for xref in range(1, doc.xref_length()):
        try:
            kind, val = doc.xref_get_key(xref, "ToUnicode")
        except Exception:
            continue
        if kind == "xref" and val:
            try:
                xrefs.add(int(val.split()[0]))
            except (ValueError, IndexError):
                pass
    return xrefs


def _emit_cmap_sections(
    bf_ranges: list[tuple[int, int, str, int]],
    bf_chars: list[tuple[str, str]],
) -> list[str]:
    parts: list[str] = []
    for start in range(0, len(bf_ranges), 100):
        chunk = bf_ranges[start : start + 100]
        parts.append(f"{len(chunk)} beginbfrange\n")
        for lo_i, hi_i, dst_h, cid_w in chunk:
            parts.append(f"<{lo_i:0{cid_w}x}> <{hi_i:0{cid_w}x}> <{dst_h}>\n")
        parts.append("endbfrange\n")
    for start in range(0, len(bf_chars), 100):
        chunk = bf_chars[start : start + 100]
        parts.append(f"{len(chunk)} beginbfchar\n")
        for src_h, dst_h in chunk:
            parts.append(f"<{src_h}> <{dst_h}>\n")
        parts.append("endbfchar\n")
    return parts


def repair_pdf_tounicode_cmaps(
    doc: pymupdf.Document,
    source_text: str = "",
    skip_xrefs: set[int] | None = None,
) -> int:
    """Fix MuPDF ToUnicode CMap glyph-index collisions after font subsetting."""
    active_remap: dict[int, int] = {}
    for bad_cp, good_cp in _COLLISION_UNICODE_REMAP.items():
        if bad_cp == 0x00A0:
            if "\u00a0" not in source_text or " " in source_text:
                active_remap[bad_cp] = good_cp
        elif chr(bad_cp) not in source_text:
            active_remap[bad_cp] = good_cp
    if not active_remap:
        return 0

    repaired = 0
    seen_tu: set[int] = set()
    hex_tok_re = re.compile(r"<([0-9a-fA-F]+)>")
    range_item_re = re.compile(r"<([0-9a-fA-F]+)>|\[([^\]]*)\]")
    sec_re = re.compile(
        r"(\d+)\s+(beginbfchar|beginbfrange)\s+(.*?)\s+(endbfchar|endbfrange)",
        re.DOTALL,
    )

    for xref in range(1, doc.xref_length()):
        try:
            kind, val = doc.xref_get_key(xref, "ToUnicode")
        except Exception:
            continue
        if kind != "xref" or not val:
            continue
        try:
            tu_xref = int(val.split()[0])
        except (ValueError, IndexError):
            continue
        if tu_xref in seen_tu or (skip_xrefs and tu_xref in skip_xrefs):
            continue
        seen_tu.add(tu_xref)

        try:
            raw_bytes = doc.xref_stream(tu_xref)
        except Exception:
            continue
        if not raw_bytes:
            continue
        cmap_txt = raw_bytes.decode("latin1", errors="replace")

        changed = False
        out_parts: list[str] = []
        pos = 0

        for sm in sec_re.finditer(cmap_txt):
            sec_kind = sm.group(2)
            body = sm.group(3)
            bf_chars: list[tuple[str, str]] = []
            bf_ranges: list[tuple[int, int, str, int]] = []
            sec_changed = False

            if sec_kind == "beginbfchar":
                tokens = hex_tok_re.findall(body)
                for i in range(0, len(tokens) - 1, 2):
                    src_h, dst_h = tokens[i], tokens[i + 1]
                    if len(dst_h) == 4:
                        dst_cp = int(dst_h, 16)
                        if dst_cp in active_remap:
                            dst_h = f"{active_remap[dst_cp]:04x}"
                            sec_changed = True
                    bf_chars.append((src_h, dst_h))
            else:
                items = list(range_item_re.finditer(body))
                idx = 0
                while idx + 2 < len(items):
                    m_lo, m_hi, m_dst = items[idx], items[idx + 1], items[idx + 2]
                    idx += 3
                    lo_h = m_lo.group(1) or "0000"
                    hi_h = m_hi.group(1) or lo_h
                    lo_i = int(lo_h, 16)
                    hi_i = int(hi_h, 16)
                    cid_w = max(4, len(lo_h))
                    if m_dst.group(1) is not None:
                        dst_h = m_dst.group(1)
                        if len(dst_h) == 4:
                            dst_start = int(dst_h, 16)
                            span_len = hi_i - lo_i + 1
                            if any((dst_start + k) in active_remap for k in range(span_len)):
                                sec_changed = True
                                for k in range(span_len):
                                    orig_cp = dst_start + k
                                    new_cp = active_remap.get(orig_cp, orig_cp)
                                    bf_chars.append((f"{lo_i + k:0{cid_w}x}", f"{new_cp:04x}"))
                            else:
                                bf_ranges.append((lo_i, hi_i, dst_h, cid_w))
                        else:
                            bf_ranges.append((lo_i, hi_i, dst_h, cid_w))
                    else:
                        arr_tokens = hex_tok_re.findall(m_dst.group(2) or "")
                        for k, dst_h in enumerate(arr_tokens):
                            if len(dst_h) == 4:
                                dst_cp = int(dst_h, 16)
                                if dst_cp in active_remap:
                                    dst_h = f"{active_remap[dst_cp]:04x}"
                                    sec_changed = True
                            bf_chars.append((f"{lo_i + k:0{cid_w}x}", dst_h))

            if not sec_changed:
                continue
            changed = True
            out_parts.append(cmap_txt[pos : sm.start()])
            out_parts.extend(_emit_cmap_sections(bf_ranges, bf_chars))
            pos = sm.end()

        if changed:
            out_parts.append(cmap_txt[pos:])
            doc.update_stream(tu_xref, "".join(out_parts).encode("latin1"))
            repaired += 1

    return repaired


def resolve_mupdf_font(family: str = "Liberation Sans", bold: bool = True) -> pymupdf.Font:
    """Resolve a UI font family into a MuPDF Font suitable for TextWriter."""
    catalog = _all_font_families()
    fam_str = family if isinstance(family, str) else ""
    if fam_str in catalog:
        canon = fam_str
        want_bold = bool(bold)
    else:
        canon, parsed_bold, _ = resolve_pdf_font_name(fam_str or "Liberation Sans")
        want_bold = bool(bold or parsed_bold)
    entry = catalog.get(canon)
    if entry:
        buf = _read_font_bytes(entry[1] if want_bold else entry[0]) or _read_font_bytes(entry[0])
        if buf:
            try:
                return pymupdf.Font(fontbuffer=buf)
            except Exception:
                pass
    fam_low = canon.lower()
    if "serif" in fam_low or "times" in fam_low or "caladea" in fam_low:
        return pymupdf.Font("tibo" if want_bold else "tiro")
    if "mono" in fam_low or "courier" in fam_low or "consolas" in fam_low:
        return pymupdf.Font("cobo" if want_bold else "cour")
    return pymupdf.Font("hebo" if want_bold else "helv")


@lru_cache(maxsize=48)
def _build_css_and_archive(families_key: tuple[str, ...]) -> tuple[str, pymupdf.Archive | None]:
    rules: list[str] = [
        "body, p, div, span { margin: 0; padding: 0; }",
        "p { margin-bottom: 3pt; }",
    ]
    catalog = _all_font_families()
    arch = pymupdf.Archive()
    added_arcs: dict[str, str] = {}

    def _add_font_file(file_ref: str) -> str | None:
        arcname = os.path.basename(file_ref)
        if arcname in added_arcs:
            return arcname
        data = _read_font_bytes(file_ref)
        if data is None:
            return None
        arch.add(data, arcname)
        added_arcs[arcname] = file_ref
        return arcname

    for family in families_key:
        entry = catalog.get(family)
        if not entry:
            continue
        reg, bold, ital, bold_ital = entry
        for file_ref, weight, style in (
            (reg, "normal", "normal"),
            (bold, "bold", "normal"),
            (ital, "normal", "italic"),
            (bold_ital, "bold", "italic"),
        ):
            arcname = _add_font_file(file_ref)
            if arcname:
                rules.append(
                    f'@font-face {{ font-family: "{family}"; src: url("{arcname}"); '
                    f"font-weight: {weight}; font-style: {style}; }}"
                )

    for generic, fallback_fams in (
        ("sans-serif", ("Liberation Sans", "Noto Sans", "DejaVu Sans")),
        ("serif", ("Liberation Serif", "Noto Serif", "DejaVu Serif")),
        ("monospace", ("Liberation Mono", "DejaVu Sans Mono", "Noto Sans Mono")),
    ):
        target = find_font_file(fallback_fams)
        if target:
            arcname = _add_font_file(target)
            if arcname:
                rules.append(f'@font-face {{ font-family: {generic}; src: url("{arcname}"); }}')

    return "\n".join(rules), (arch if added_arcs else None)


def get_font_resources_for_html(html_str: str) -> tuple[str, pymupdf.Archive | None]:
    """Return minimal (css, Archive) containing only the fonts referenced by CSS font-family rules."""
    raw_html = html_str if isinstance(html_str, str) else ""
    unescaped = html_lib.unescape(raw_html)
    font_decls = " , ".join(re.findall(r"font-family\s*:([^;<>]+)", unescaped, re.I)).lower()
    if not font_decls:
        return _build_css_and_archive(())
    catalog = _all_font_families()
    matched: list[str] = []
    for fam in catalog:
        fam_low = fam.lower()
        if fam_low not in font_decls:
            continue
        pat = rf"(?:^|['\":,\s]){re.escape(fam_low)}(?:['\",\s]|$)"
        if re.search(pat, font_decls):
            matched.append(fam)
    return _build_css_and_archive(tuple(sorted(matched)))


@lru_cache(maxsize=1)
def get_font_archive() -> pymupdf.Archive | None:
    """Create a cached in-memory MuPDF Archive containing curated open-source fonts."""
    return _build_css_and_archive(tuple(sorted(FONT_CATALOG.keys())))[1]


@lru_cache(maxsize=1)
def build_mupdf_font_css() -> str:
    """Build @font-face rules for MuPDF Story/insert_htmlbox matching Linux fonts."""
    return _build_css_and_archive(tuple(sorted(FONT_CATALOG.keys())))[0]
