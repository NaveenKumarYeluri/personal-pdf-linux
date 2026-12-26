"""Document-level PDF operations (slice 1): split, merge, organize, watermark, metadata, security."""

from __future__ import annotations

import math
import os
import re
import tempfile
from dataclasses import dataclass

import pymupdf

from app.core.fonts import resolve_mupdf_font

A4_WIDTH = 595.28
A4_HEIGHT = 841.89


@dataclass
class PageOp:
    """Single page operation for the organizer."""

    original_index: int | None  # None means insert blank page (matches neighbor/source size or A4)
    rotation_delta: int = 0


def parse_page_ranges(range_str: str, total_pages: int) -> list[tuple[int, int]]:
    """
    Validate and parse comma-separated 1-based page ranges like '1-3, 5, 7-10'.
    Raises ValueError on malformed or out-of-bounds input.
    """
    if not isinstance(range_str, str) or not range_str.strip():
        raise ValueError("Please enter page ranges (e.g. 1-2, 3-5).")
    if isinstance(total_pages, bool) or not isinstance(total_pages, int) or total_pages <= 0:
        raise ValueError("The PDF document contains no pages.")

    normalized = range_str.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-")
    segments = [seg.strip() for seg in normalized.split(",") if seg.strip()]
    if not segments:
        raise ValueError("Please enter valid page ranges (e.g. 1-2, 3-5).")

    parsed: list[tuple[int, int]] = []
    for seg in segments:
        single_m = re.match(r"^(\d+)$", seg, re.ASCII)
        range_m = re.match(r"^(\d+)\s*-\s*(\d+)$", seg, re.ASCII)
        if not single_m and not range_m:
            raise ValueError(
                f'Invalid page range "{seg}". Use numbers and hyphens (e.g. 1-3, 5).'
            )
        if single_m:
            start = end = int(single_m.group(1))
        else:
            start = int(range_m.group(1))
            end = int(range_m.group(2))

        if start < 1 or end < 1:
            raise ValueError("Page numbers must be 1 or greater.")
        if start > total_pages or end > total_pages:
            raise ValueError(
                f"Range {start}-{end} exceeds document total pages ({total_pages})."
            )
        if start > end:
            raise ValueError(
                f'Invalid range "{seg}": start page ({start}) cannot exceed end page ({end}).'
            )
        parsed.append((start, end))
    return parsed


def _remap_toc_for_page_range(src_toc: list, start0: int, end0: int) -> list[list]:
    """Filter and rebase 1-based TOC entries falling within 0-based [start0, end0]."""
    sub_toc: list[list] = []
    prev_lvl = 0
    for item in src_toc or []:
        if not isinstance(item, (list, tuple)) or len(item) < 3:
            continue
        try:
            raw_lvl = int(item[0])
            p1 = int(item[2])
        except (TypeError, ValueError):
            continue
        if not (start0 + 1 <= p1 <= end0 + 1):
            continue
        lvl = max(1, raw_lvl)
        safe_lvl = 1 if prev_lvl == 0 else max(1, min(lvl, prev_lvl + 1))
        sub_toc.append([safe_lvl, str(item[1]), p1 - start0])
        prev_lvl = safe_lvl
    return sub_toc


def _clean_pdf_stem(base_name: str) -> str:
    if not isinstance(base_name, str):
        return "document"
    clean = re.sub(r"\.pdf$", "", base_name.strip(), flags=re.I).strip()
    return clean or "document"


def split_pdf_by_ranges(
    pdf_bytes: bytes, range_str: str, base_name: str = "document"
) -> list[tuple[str, bytes]]:
    """Split PDF into separate PDF byte buffers matching the validated page ranges."""
    src = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        total_pages = len(src)
        ranges = parse_page_ranges(range_str, total_pages)
        src_toc = src.get_toc(simple=True) or []

        outputs: list[tuple[str, bytes]] = []
        clean_base = _clean_pdf_stem(base_name)
        seen_names: dict[str, int] = {}
        for start, end in ranges:
            out_doc = pymupdf.open()
            try:
                out_doc.insert_pdf(src, from_page=start - 1, to_page=end - 1)
                sub_toc = _remap_toc_for_page_range(src_toc, start - 1, end - 1)
                if sub_toc:
                    out_doc.set_toc(sub_toc)
                label = f"page_{start}" if start == end else f"pages_{start}-{end}"
                stem = f"{clean_base}_{label}"
                count = seen_names.get(stem, 0) + 1
                seen_names[stem] = count
                fname = f"{stem}.pdf" if count == 1 else f"{stem}_{count}.pdf"
                outputs.append((fname, out_doc.tobytes(deflate=True, garbage=3)))
            finally:
                out_doc.close()
        return outputs
    finally:
        src.close()


def split_pdf_every_n(
    pdf_bytes: bytes, pages_per_file: int = 1, base_name: str = "document"
) -> list[tuple[str, bytes]]:
    """Split PDF into consecutive chunks of at most pages_per_file pages each."""
    if isinstance(pages_per_file, bool) or not isinstance(pages_per_file, int) or pages_per_file < 1:
        raise ValueError("Pages per split file must be an integer of 1 or greater.")
    src = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        total_pages = len(src)
        if total_pages <= 0:
            raise ValueError("The PDF document contains no pages.")
        src_toc = src.get_toc(simple=True) or []
        outputs: list[tuple[str, bytes]] = []
        clean_base = _clean_pdf_stem(base_name)
        for start0 in range(0, total_pages, pages_per_file):
            end0 = min(total_pages - 1, start0 + pages_per_file - 1)
            out_doc = pymupdf.open()
            try:
                out_doc.insert_pdf(src, from_page=start0, to_page=end0)
                sub_toc = _remap_toc_for_page_range(src_toc, start0, end0)
                if sub_toc:
                    out_doc.set_toc(sub_toc)
                label = f"page_{start0 + 1}" if start0 == end0 else f"pages_{start0 + 1}-{end0 + 1}"
                outputs.append((f"{clean_base}_{label}.pdf", out_doc.tobytes(deflate=True, garbage=3)))
            finally:
                out_doc.close()
        return outputs
    finally:
        src.close()


def merge_pdfs(pdf_bytes_list: list[bytes]) -> bytes:
    """Concatenate multiple PDFs into one document while preserving/offsetting outlines."""
    if not pdf_bytes_list:
        raise ValueError("At least one PDF is required to merge.")
    merged = pymupdf.open()
    try:
        combined_toc: list[list] = []
        for raw in pdf_bytes_list:
            part = pymupdf.open(stream=raw, filetype="pdf")
            try:
                if part.needs_pass:
                    raise ValueError("Password-protected PDFs must be unlocked before combining.")
                page_offset = len(merged)
                part_len = len(part)
                part_toc = part.get_toc(simple=True) or []
                merged.insert_pdf(part)
            finally:
                part.close()
            if part_len <= 0:
                continue
            prev_lvl = 0
            for item in part_toc:
                if not isinstance(item, (list, tuple)) or len(item) < 3:
                    continue
                try:
                    raw_lvl = int(item[0])
                    raw_p1 = int(item[2])
                except (TypeError, ValueError):
                    continue
                lvl = max(1, raw_lvl)
                lvl = 1 if prev_lvl == 0 else min(lvl, prev_lvl + 1)
                safe_p1 = min(max(1, raw_p1), part_len)
                combined_toc.append([lvl, str(item[1]), page_offset + safe_p1])
                prev_lvl = lvl
        if combined_toc:
            merged.set_toc(combined_toc)
        return merged.tobytes(deflate=True, garbage=3)
    finally:
        merged.close()


def organize_pages(pdf_bytes: bytes, operations: list[PageOp]) -> bytes:
    """Rebuild PDF according to reorder, rotation, deletion, duplication, and blank-page ops."""
    src = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    out_doc = pymupdf.open()
    try:
        old_toc = src.get_toc(simple=True)
        old_to_new: dict[int, int] = {}

        for op in operations:
            if op.original_index is None:
                ref_rect = out_doc[-1].rect if len(out_doc) > 0 else (src[0].rect if len(src) > 0 else None)
                bw = ref_rect.width if ref_rect is not None else A4_WIDTH
                bh = ref_rect.height if ref_rect is not None else A4_HEIGHT
                page = out_doc.new_page(width=bw, height=bh)
                if op.rotation_delta:
                    page.set_rotation(op.rotation_delta % 360)
            elif 0 <= op.original_index < len(src):
                out_doc.insert_pdf(src, from_page=op.original_index, to_page=op.original_index)
                page = out_doc[-1]
                if op.rotation_delta:
                    page.set_rotation((page.rotation + op.rotation_delta) % 360)
                old_to_new.setdefault(op.original_index + 1, len(out_doc))

        if len(out_doc) == 0:
            out_doc.new_page(width=A4_WIDTH, height=A4_HEIGHT)

        if old_toc and old_to_new:
            remapped_toc: list[list] = []
            prev_lvl = 0
            for item in old_toc:
                if not isinstance(item, (list, tuple)) or len(item) < 3:
                    continue
                try:
                    lvl, p1 = int(item[0]), int(item[2])
                except (TypeError, ValueError):
                    continue
                if p1 not in old_to_new:
                    continue
                safe_lvl = 1 if prev_lvl == 0 else max(1, min(lvl, prev_lvl + 1))
                remapped_toc.append([safe_lvl, str(item[1]), old_to_new[p1]])
                prev_lvl = safe_lvl
            if remapped_toc:
                out_doc.set_toc(remapped_toc)

        return out_doc.tobytes(deflate=True, garbage=3)
    finally:
        out_doc.close()
        src.close()


def _hex_to_rgb01(hex_color: str) -> tuple[float, float, float]:
    if not isinstance(hex_color, str):
        return (0.0, 0.0, 0.0)
    clean = hex_color.strip().lstrip("#")
    if len(clean) == 3:
        clean = "".join(ch * 2 for ch in clean)
    if len(clean) != 6:
        return (0.0, 0.0, 0.0)
    try:
        return (
            int(clean[0:2], 16) / 255.0,
            int(clean[2:4], 16) / 255.0,
            int(clean[4:6], 16) / 255.0,
        )
    except ValueError:
        return (0.0, 0.0, 0.0)


def apply_watermark(
    pdf_bytes: bytes,
    text: str = "CONFIDENTIAL",
    angle: int = 45,
    opacity: float = 0.25,
    font_size: int = 48,
    color_hex: str = "#ff0000",
    font_family: str = "Helvetica",
) -> bytes:
    """Apply a centered vector text watermark across every page of the document."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        label = (text or "CONFIDENTIAL").strip() or "CONFIDENTIAL"
        rgb = _hex_to_rgb01(color_hex)
        try:
            raw_opac = float(opacity) if not isinstance(opacity, bool) else 0.25
        except (TypeError, ValueError):
            raw_opac = 0.25
        if not math.isfinite(raw_opac):
            raw_opac = 0.25
        opac = max(0.05, min(1.0, raw_opac))

        try:
            raw_angle = float(angle) if not isinstance(angle, bool) else 45.0
        except (TypeError, ValueError):
            raw_angle = 45.0
        if not math.isfinite(raw_angle):
            raw_angle = 45.0

        if isinstance(font_size, bool) or not isinstance(font_size, (int, float)) or not math.isfinite(font_size):
            fsize = 48
        else:
            fsize = max(10, min(160, int(font_size)))

        font = (
            pymupdf.Font("helv")
            if (font_family or "").lower() in ("helv", "helvetica")
            else resolve_mupdf_font(font_family, bold=True)
        )
        text_w = font.text_length(label, fontsize=fsize)
        text_h = fsize * 0.72

        for page in doc:
            rect = page.rect
            cx = rect.width / 2.0
            cy = rect.height / 2.0
            ctr = pymupdf.Point(cx, cy)
            orig = pymupdf.Point(cx - text_w / 2.0, cy + text_h / 2.0)
            mat = pymupdf.Matrix(raw_angle)
            rot = int(page.rotation or 0) % 360
            if rot == 0:
                tw = pymupdf.TextWriter(page.rect)
                tw.append(orig, label, font=font, fontsize=fsize)
                tw.write_text(page, color=rgb, opacity=opac, morph=(ctr, mat))
            else:
                td = pymupdf.open()
                try:
                    tp = td.new_page(width=rect.width, height=rect.height)
                    tw = pymupdf.TextWriter(tp.rect)
                    tw.append(orig, label, font=font, fontsize=fsize)
                    tw.write_text(tp, color=rgb, opacity=opac, morph=(ctr, mat))
                    page.show_pdf_page(page.mediabox, td, 0, rotate=rot)
                finally:
                    td.close()

        return doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()


def get_metadata(pdf_bytes: bytes) -> dict[str, str | int]:
    """Read document metadata dictionary and page count."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        meta = doc.metadata or {}
        return {
            "title": meta.get("title") or "",
            "author": meta.get("author") or "",
            "subject": meta.get("subject") or "",
            "keywords": meta.get("keywords") or "",
            "creator": meta.get("creator") or "",
            "producer": meta.get("producer") or "",
            "pageCount": len(doc),
        }
    finally:
        doc.close()


def update_metadata(pdf_bytes: bytes, meta: dict[str, str]) -> bytes:
    """Update PDF Title, Author, Subject, and Keywords."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        current = dict(doc.metadata or {})
        for key in ("title", "author", "subject", "keywords", "creator"):
            if key in meta:
                val = meta[key]
                current[key] = "" if val is None else str(val)
        doc.set_metadata(current)
        return doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()


def encrypt_pdf_aes256(
    pdf_bytes: bytes,
    password: str,
    allow_print: bool = True,
    allow_copy: bool = True,
) -> bytes:
    """Password-protect a PDF using AES-256 encryption."""
    if not isinstance(password, str) or not password.strip():
        raise ValueError("A non-empty password is required to encrypt the PDF.")
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        perms = pymupdf.PDF_PERM_ACCESSIBILITY
        if allow_print:
            perms |= pymupdf.PDF_PERM_PRINT | pymupdf.PDF_PERM_PRINT_HQ
        if allow_copy:
            perms |= pymupdf.PDF_PERM_COPY
        return doc.tobytes(
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw=password,
            permissions=perms,
            deflate=True,
            garbage=3,
        )
    finally:
        doc.close()


def write_bytes_atomic(dest_path: str, data: bytes) -> None:
    """Write PDF safely through a unique sibling temp file before replacing the destination."""
    parent = os.path.dirname(os.path.abspath(dest_path))
    os.makedirs(parent, exist_ok=True)
    base = os.path.basename(dest_path)
    fd, tmp_path = tempfile.mkstemp(prefix=f".{base}.", suffix=".tmp", dir=parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, dest_path)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise
