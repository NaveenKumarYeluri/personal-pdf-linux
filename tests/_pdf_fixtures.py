"""Programmatically generated PDF fixtures for GUI and text-editing ported tests.

No real PDFs, personal data, or scanned signatures are stored in the repository.
All content uses fictional Indian names and synthetic SQL-Server-like notes so the
ported Windows test-suites can exercise rich layouts (centered headings, inline
bold spans, links, dark code boxes, images, and multi-page reflow) on Linux.
"""

from __future__ import annotations

import io
import tempfile
from functools import lru_cache
from pathlib import Path

import pymupdf

from app.core.fonts import get_font_resources_for_html

# Canonical URL mirrored from the upstream test expectations.
SYS_PARTITIONS_URL = (
    "https://docs.microsoft.com/en-us/sql/relational-databases/"
    "system-catalog-views/sys-partitions-transact-sql"
)


def _solid_png(width: int, height: int, rgb: tuple[int, int, int]) -> bytes:
    """Return a tiny solid-colour PNG without requiring an external image file."""
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (width, height), rgb).save(buf, format="PNG")
    return buf.getvalue()


def _insert_png(page: pymupdf.Page, rect: tuple[float, float, float, float], rgb: tuple[int, int, int]) -> None:
    data = _solid_png(48, 28, rgb)
    page.insert_image(pymupdf.Rect(*rect), stream=data)


def _centered_text(page: pymupdf.Page, y: float, text: str, size: float, fontname: str = "hebo") -> None:
    font = pymupdf.Font(fontname)
    width = font.text_length(text, fontsize=size)
    x = (page.rect.width - width) / 2.0
    page.insert_text((x, y), text, fontname=fontname, fontsize=size, color=(0, 0, 0))


@lru_cache(maxsize=1)
def rich_pdf_bytes() -> bytes:
    """Build a 13-page synthetic PDF with 20 embedded images and rich text features."""
    doc = pymupdf.open()
    try:
        page_w, page_h = 595.28, 841.89
        p0 = doc.new_page(width=page_w, height=page_h)

        _centered_text(p0, 60, "SQL Server Table Structure", 18)
        p0.insert_text((48, 92), "Physical Implementation:", fontname="hebo", fontsize=14, color=(0, 0, 0))

        body_html = (
            "<div style=\"font-family:'Liberation Sans',sans-serif;font-size:12pt;color:#000000;\">"
            "<p>Physically, SQL Server tables store rows in <b>8 KB pages</b> and extents so the "
            "storage engine can locate data quickly. Every page belongs to a specific allocation unit "
            "for a partition.</p></div>"
        )
        css, arch = get_font_resources_for_html(body_html)
        p0.insert_htmlbox(pymupdf.Rect(48, 108, 548, 196), body_html, css=css, archive=arch)

        _insert_png(p0, (48, 212, 168, 272), (37, 99, 235))

        heap_html = (
            "<div style=\"font-family:'Liberation Sans',sans-serif;font-size:12pt;color:#000000;\">"
            "<p>In the Heap table, data rows are not stored in any particular order; the heap collects "
            "pages for the rows in the heap table. Heap tables are useful for unordered staging loads, "
            "(OLAP) and (RID) lookups, and non-clustered bulk inserts.</p></div>"
        )
        heap_css, heap_arch = get_font_resources_for_html(heap_html)
        p0.insert_htmlbox(pymupdf.Rect(48, 292, 548, 360), heap_html, css=heap_css, archive=heap_arch)

        sys_html = (
            "<div style=\"font-family:'Liberation Sans',sans-serif;font-size:12pt;color:#000000;\">"
            "<p>When you store data in tables, query sys.partitions and sys.allocation_units to inspect "
            "the specific partition rows and the allocation units belonging to each object.</p></div>"
        )
        sys_css, sys_arch = get_font_resources_for_html(sys_html)
        p0.insert_htmlbox(pymupdf.Rect(48, 384, 548, 452), sys_html, css=sys_css, archive=sys_arch)
        link_rects = p0.search_for("sys.partitions")
        if not link_rects:
            link_rects = [pymupdf.Rect(48, 398, 160, 420)]
        p0.insert_link(
            {
                "kind": pymupdf.LINK_URI,
                "from": link_rects[0] + (-2, -2, 2, 2),
                "uri": SYS_PARTITIONS_URL,
            }
        )

        p0.insert_text((48, 520), "Heap Table:", fontname="hebo", fontsize=14, color=(0, 0, 0))
        p0.insert_htmlbox(
            pymupdf.Rect(48, 532, 548, 590),
            "<div style=\"font-family:'Liberation Sans',sans-serif;font-size:12pt;color:#000000;\">"
            "<p>Heap pages are scanned sequentially during table scans and use IAM chains to "
            "track their extents.</p></div>",
            css=heap_css,
            archive=heap_arch,
        )

        p0.insert_text(
            (48, 700),
            "Heap forwarding pointers keep rows reachable after page splits.",
            fontname="helv",
            fontsize=12,
            color=(0, 0, 0),
        )

        # Page 1: contains another Heap hit so search navigation crosses pages.
        p1 = doc.new_page(width=page_w, height=page_h)
        p1.insert_text((48, 70), "Heap overview on page two.", fontname="helv", fontsize=12)
        p1.insert_text(
            (48, 100),
            "Reviewed by Priya Nair and Rohan Verma for the storage notes.",
            fontname="helv",
            fontsize=12,
        )
        _insert_png(p1, (48, 140, 168, 200), (16, 185, 129))

        # Pages 2 and 3: filler pages with images.
        p2 = doc.new_page(width=page_w, height=page_h)
        p2.insert_text((48, 70), "Page 3 — Extent Allocation Notes", fontname="hebo", fontsize=14)
        _insert_png(p2, (48, 100, 168, 160), (245, 158, 11))
        _insert_png(p2, (190, 100, 310, 160), (139, 92, 246))

        p3 = doc.new_page(width=page_w, height=page_h)
        p3.insert_text((48, 70), "Page 4 — IAM and Extent Notes", fontname="hebo", fontsize=14)
        _insert_png(p3, (48, 100, 168, 160), (236, 72, 153))
        _insert_png(p3, (190, 100, 310, 160), (20, 184, 166))

        # Page 4: centered heading above a dark monospace code box.
        p4 = doc.new_page(width=page_w, height=page_h)
        _centered_text(p4, 70, "SQL Server index structure", 16)
        p4.draw_rect(
            pymupdf.Rect(48, 110, 548, 230),
            color=None,
            fill=(0.2, 0.2, 0.2),
            width=0,
        )
        p4.insert_text(
            (60, 140),
            "1. SELECT Obj.name\nFROM sys.allocation_units\nWHERE Obj.name = 'orders'",
            fontname="cour",
            fontsize=11,
            color=(1, 1, 1),
        )
        _insert_png(p4, (48, 260, 168, 320), (234, 88, 12))

        # Remaining pages 5..12 with distributed unique images (total = 20).
        image_plan: dict[int, list[tuple[tuple[float, float, float, float], tuple[int, int, int]]]] = {
            5: [((48, 100, 168, 160), (99, 102, 241))],
            6: [
                ((48, 100, 168, 160), (14, 165, 233)),
                ((190, 100, 310, 160), (34, 197, 94)),
            ],
            7: [((48, 100, 168, 160), (239, 68, 68))],
            8: [
                ((48, 100, 168, 160), (168, 85, 247)),
                ((190, 100, 310, 160), (234, 179, 8)),
            ],
            9: [
                ((48, 100, 168, 160), (6, 182, 212)),
                ((190, 100, 310, 160), (132, 204, 22)),
            ],
            10: [
                ((48, 100, 168, 160), (244, 63, 94)),
                ((190, 100, 310, 160), (124, 58, 237)),
            ],
            11: [
                ((48, 100, 168, 160), (2, 132, 199)),
                ((190, 100, 310, 160), (22, 163, 74)),
            ],
            12: [((48, 100, 168, 160), (180, 83, 9))],
        }
        for page_no in range(5, 13):
            page = doc.new_page(width=page_w, height=page_h)
            page.insert_text((48, 70), f"Page {page_no + 1} — Storage Reference", fontname="hebo", fontsize=14)
            page.insert_text(
                (48, 640),
                "Reference notes prepared by Kabir Reddy, Meera Deshmukh and Sneha Kulkarni.",
                fontname="helv",
                fontsize=11,
            )
            for rect, rgb in image_plan[page_no]:
                _insert_png(page, rect, rgb)

        doc.set_toc(
            [
                [1, "Physical Implementation", 1],
                [1, "SQL Server index structure", 5],
            ]
        )
        return doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()


@lru_cache(maxsize=1)
def rich_pdf_path() -> Path:
    """Write :func:`rich_pdf_bytes` to a temp file and return its path.

    Tests use ``win.open_pdf_path(str(...))`` and expect a real file on disk.
    """
    path = Path(tempfile.gettempdir()) / "personal_pdf_suite_linux_rich_fixture.pdf"
    if not path.exists() or path.read_bytes() != rich_pdf_bytes():
        path.write_bytes(rich_pdf_bytes())
    return path
