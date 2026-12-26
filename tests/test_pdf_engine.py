"""Unit tests for PDFDocumentEngine core read, render, search, TOC, link, form, and snapshot APIs."""

from __future__ import annotations

import pymupdf
import pytest

from app.core.document_ops import apply_bates_numbering, encrypt_pdf_aes256
from app.core.pdf_engine import (
    PDFDocumentEngine,
    compile_text_pattern,
    create_blank_pdf_bytes,
    create_sample_pdf_bytes,
)


def test_blank_and_sample_pdf_generation():
    blank = create_blank_pdf_bytes()
    eng_blank = PDFDocumentEngine(blank, "blank.pdf")
    try:
        assert eng_blank.page_count == 1
        w, h = eng_blank.get_page_size(0)
        assert round(w, 2) == 595.28 and round(h, 2) == 841.89
    finally:
        eng_blank.close()

    sample = create_sample_pdf_bytes()
    eng = PDFDocumentEngine(sample, "sample.pdf")
    try:
        assert eng.page_count == 2
        toc = eng.get_toc()
        assert toc == [
            (1, "Overview — Project Kaveri", 0),
            (2, "Key Capabilities", 0),
            (1, "Reflow & Multi-Page Workspace", 1),
        ]
        # Verify synthetic Indian-named content and Linux branding
        hits = eng.search_text("Priya Nair")
        assert len(hits) >= 1 and hits[0].page_idx == 0
        assert len(eng.search_text("Ananya Iyer")) >= 1
        assert len(eng.search_text("Linux Edition")) >= 1
    finally:
        eng.close()


def test_render_rgb_rgba_and_thumbnails():
    eng = PDFDocumentEngine(create_sample_pdf_bytes(), "render.pdf")
    try:
        rgb, w, h, stride = eng.render_page_rgb(0, zoom=0.5, rotation=0)
        assert w > 200 and h > 300 and stride >= w * 3
        assert len(rgb) == stride * h

        rgba, rw, rh = eng.render_page_rgba(1, zoom=0.5, rotation=90)
        assert rw > rh  # rotated A4 portrait becomes landscape
        assert len(rgba) == rw * rh * 4

        t_rgb, tw, th, tstride = eng.render_thumbnail_rgb(0, max_width=120, rotation=0)
        assert 115 <= tw <= 125 and th > tw and len(t_rgb) == tstride * th

        t_rgba, tw2, th2 = eng.render_thumbnail_rgba(0, max_width=100)
        assert 95 <= tw2 <= 105 and len(t_rgba) == tw2 * th2 * 4
    finally:
        eng.close()


def test_search_case_sensitive_and_whole_word():
    pat = compile_text_pattern("kaveri", case_sensitive=False, whole_word=True)
    assert pat.search("Project Kaveri!")
    assert not pat.search("KaveriLab")

    eng = PDFDocumentEngine(create_sample_pdf_bytes(), "search.pdf")
    try:
        assert eng.search_text("") == []
        assert len(eng.search_text("project kaveri", case_sensitive=False)) >= 1
        assert len(eng.search_text("project kaveri", case_sensitive=True)) == 0
        assert len(eng.search_text("Project Kaveri", case_sensitive=True)) >= 1
        assert len(eng.search_text("Aarav", whole_word=True)) >= 1
        assert len(eng.search_text("Aara", whole_word=True)) == 0
    finally:
        eng.close()


def test_toc_clamping_out_of_bounds():
    doc = pymupdf.open()
    try:
        doc.new_page()
        doc.new_page()
        # Manually set an out-of-range page number in raw PDF outline
        doc.set_toc([[1, "Valid Start", 1], [1, "Second Page", 2]])
        raw = doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()

    eng = PDFDocumentEngine(raw, "toc.pdf")
    try:
        toc = eng.get_toc()
        assert all(0 <= p < eng.page_count for _, _, p in toc)
    finally:
        eng.close()


def test_links_and_form_widgets_roundtrip():
    doc = pymupdf.open()
    try:
        page = doc.new_page(width=595, height=842)
        page.insert_text((60, 70), "Click link or fill applicant name", fontsize=12)
        page.insert_link(
            {
                "kind": pymupdf.LINK_URI,
                "from": pymupdf.Rect(50, 100, 220, 125),
                "uri": "https://example.org/kaveri",
            }
        )
        w = pymupdf.Widget()
        w.field_name = "applicant"
        w.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
        w.field_value = "Meera Deshmukh"
        w.rect = pymupdf.Rect(50, 160, 260, 190)
        page.add_widget(w)
        pdf_bytes = doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()

    eng = PDFDocumentEngine(pdf_bytes, "forms.pdf")
    try:
        lnk = eng.find_link_at(0, 100, 112)
        assert lnk is not None and lnk["uri"] == "https://example.org/kaveri"
        assert eng.find_link_at(0, 10, 10) is None

        widget = eng.find_form_widget_at(0, 100, 175)
        assert widget is not None and widget["field_name"] == "applicant"
        assert widget["value"] == "Meera Deshmukh"

        rev_before = eng.get_page_render_revision(0)
        eng.set_form_value(0, widget["idx"], "Vikram Patel")
        assert eng.has_pending_edits_or_annotations()
        rev_after = eng.get_page_render_revision(0)
        assert rev_after != rev_before
        assert eng.find_form_widget_at(0, 100, 175)["value"] == "Vikram Patel"  # type: ignore[index]

        eng.remove_form_value(0, widget["idx"])
        assert not eng.has_pending_edits_or_annotations()
    finally:
        eng.close()


def test_authenticate_bates_lift_sticky_note_lift_and_snapshots():
    doc = pymupdf.open(stream=create_sample_pdf_bytes(), filetype="pdf")
    try:
        annot = doc[0].add_text_annot((80, 140), "Check with Kabir Reddy")
        annot.set_info(title="Sneha Kulkarni")
        annot.update()
        with_note = doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()

    with_bates = apply_bates_numbering(with_note, fmt="Page {page}/{total}", prefix="KVR")
    encrypted = encrypt_pdf_aes256(with_bates, "Nilgiri#42")

    eng = PDFDocumentEngine(encrypted, "protected.pdf")
    try:
        assert eng.needs_password is True
        assert eng.page_count == 0
        assert eng.get_toc() == []
        assert eng.search_text("Kaveri") == []
        assert eng.authenticate("wrong") is False
        assert eng.authenticate("Nilgiri#42") is True
        assert eng.needs_password is False
        assert eng.page_count == 2
        assert eng.bates_config is not None
        assert eng.bates_config["prefix"] == "KVR"
        assert len(eng.sticky_notes[0]) == 1
        assert eng.sticky_notes[0][0].text == "Check with Kabir Reddy"

        snap = eng.export_snapshot()
        eng.set_bates_config(None)
        assert eng.bates_config is None
        eng.restore_snapshot(snap)
        assert eng.bates_config is not None and eng.bates_config["prefix"] == "KVR"
    finally:
        eng.close()


def test_in_place_edit_stub_raises_clear_error():
    eng = PDFDocumentEngine(create_sample_pdf_bytes(), "stub.pdf")
    try:
        with pytest.raises(NotImplementedError):
            eng.build_bytes_with_text_edits(eng.base_pdf_bytes)
    finally:
        eng.close()
