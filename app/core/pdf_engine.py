"""Core PDF rendering, search, TOC, link, form, and snapshot engine (LNX-003 slice)."""

from __future__ import annotations

import copy
import re

import pymupdf

from app.core.document_ops import apply_bates_to_doc, normalize_bates_config, strip_bates_from_doc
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
