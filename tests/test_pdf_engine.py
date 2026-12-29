"""Unit tests for PDFDocumentEngine core read, render, search, TOC, link, form, and snapshot APIs."""

from __future__ import annotations

import pymupdf
import pytest

from app.core.document_ops import apply_bates_numbering, encrypt_pdf_aes256
from app.core.models import (
    FloatingTextBox,
    InkStroke,
    RedactionBox,
    ShapeItem,
    StampItem,
    StickyNote,
    TextEditOp,
    TextMarkup,
    WhiteoutBox,
)
from app.core.pdf_engine import (
    PDFDocumentEngine,
    build_pdf_from_word_flow_html,
    build_word_flow_document,
    compile_text_pattern,
    create_blank_pdf_bytes,
    create_sample_pdf_bytes,
    measure_html_height,
    plan_word_flow_edits,
    qt_html_to_clean_html,
    split_html_to_fit,
)
from app.core.signature import render_typed_signature_png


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


def test_html_measure_clean_and_split_to_fit():
    clean = qt_html_to_clean_html(
        '<html><body style="font-weight:bold;"><p>Hello <i>Priya Nair</i></p></body></html>',
        default_font="Liberation Sans",
        default_size_pt=12.0,
        default_color="#112233",
    )
    assert "font-weight:bold;" in clean
    assert "Priya Nair" in clean
    assert measure_html_height(clean, 300.0) > 10.0

    long_para = " ".join(["Kaveri"] * 80)
    big_html = (
        '<div style="font-family:\'Liberation Sans\',sans-serif;font-size:12.0pt;'
        f'color:#000000;line-height:1.25;"><p>{long_para}</p></div>'
    )
    fit_html, over_html = split_html_to_fit(
        big_html,
        long_para,
        width_pt=180.0,
        avail_height_pt=45.0,
        default_font="Liberation Sans",
        default_size_pt=12.0,
        default_color="#000000",
        line_height_ratio=1.25,
    )
    assert fit_html and over_html


def test_text_block_extraction_in_place_edit_and_prune():
    eng = PDFDocumentEngine(create_sample_pdf_bytes(), "edit.pdf")
    try:
        blocks = eng.extract_text_blocks(0)
        assert len(blocks) >= 2
        target = next(b for b in blocks if "Priya Nair" in b.plain_text)
        cx = (target.rect[0] + target.rect[2]) / 2.0
        cy = (target.rect[1] + target.rect[3]) / 2.0
        hit = eng.find_block_at(0, cx, cy)
        assert hit is not None and hit.block_id == target.block_id

        new_html = target.html.replace("Priya Nair", "Divya Joshi")
        op = TextEditOp(
            edit_id="ed1",
            page_idx=0,
            orig_rect=target.rect,
            target_rect=target.rect,
            original_text=target.plain_text,
            original_html=target.html,
            new_text=target.plain_text.replace("Priya Nair", "Divya Joshi"),
            new_html=new_html,
            font_family=target.font_family,
            font_size=target.font_size,
            color_hex=target.color_hex,
            line_height_ratio=target.line_height_ratio,
            block_id=target.block_id,
        )
        eng.set_in_place_edit(op)
        built = eng.build_bytes_with_text_edits(eng.base_pdf_bytes)
        d = pymupdf.open(stream=built, filetype="pdf")
        try:
            page_txt = d[0].get_text()
            assert "Divya Joshi" in page_txt
            assert "Priya Nair" not in page_txt
        finally:
            d.close()

        # Removing the last edit on a page must prune the empty page dict (upstream b11cc4b)
        removed = eng.remove_in_place_edit(0, target.block_id)
        assert removed is not None and removed.edit_id == "ed1"
        assert 0 not in eng.in_place_edits
    finally:
        eng.close()


def test_find_and_replace_in_blocks():
    eng = PDFDocumentEngine(create_sample_pdf_bytes(), "replace.pdf")
    try:
        assert eng.count_block_matches("Aarav Sharma") == 1
        planned, count = eng.replace_text_in_blocks("Aarav Sharma", "Vikram Patel", replace_all=True)
        assert count == 1 and len(planned) == 1
        built = eng.build_final_pdf_bytes()
        d = pymupdf.open(stream=built, filetype="pdf")
        try:
            txt = d[0].get_text()
            assert "Vikram Patel" in txt
            assert "Aarav Sharma" not in txt
        finally:
            d.close()
    finally:
        eng.close()


def test_burn_in_overlays_and_permanent_redaction():
    eng = PDFDocumentEngine(create_sample_pdf_bytes(), "burn.pdf")
    try:
        eng.whiteouts[0] = [WhiteoutBox(page_idx=0, rect=(10, 10, 30, 30))]
        eng.markups[0] = [
            TextMarkup(page_idx=0, markup_type="highlight", rects=[(44, 112, 180, 126)]),
            TextMarkup(page_idx=0, markup_type="underline", rects=[(44, 130, 180, 144)]),
            TextMarkup(page_idx=0, markup_type="strikethrough", rects=[(44, 148, 180, 162)]),
        ]
        eng.ink_strokes[0] = [InkStroke(page_idx=0, points=[(10, 40), (60, 80)], color_hex="#2563eb")]
        eng.shapes[0] = [ShapeItem(page_idx=0, shape_type="arrow", rect=(20, 200, 120, 240))]
        eng.text_boxes[0] = [
            FloatingTextBox(
                page_idx=0,
                rect=(44, 520, 320, 560),
                html="<p>Approved by <b>Sneha Kulkarni</b></p>",
                plain_text="Approved by Sneha Kulkarni",
            )
        ]
        sig_png = render_typed_signature_png("Kabir Reddy", "#0033aa")
        eng.stamps[0] = [
            StampItem(page_idx=0, kind="stamp", rect=(340, 520, 490, 565), text="APPROVED"),
            StampItem(page_idx=0, kind="image", rect=(340, 580, 490, 620), image_bytes=sig_png, rotation=0.0, opacity=1.0),
        ]
        eng.sticky_notes[0] = [StickyNote(page_idx=0, x=500, y=100, text="Verified", author="Meera Deshmukh")]
        eng.custom_bookmarks.append(("Custom Note — Kaveri", 1))
        eng.set_bates_config({"fmt": "Page {page}/{total}", "prefix": "BLR"})

        final_bytes = eng.build_final_pdf_bytes()
        d = pymupdf.open(stream=final_bytes, filetype="pdf")
        try:
            txt0 = d[0].get_text()
            assert "Sneha Kulkarni" in txt0
            assert "APPROVED" in txt0
            assert "BLR Page 1/2" in txt0
            assert any("Verified" in (a.info.get("content") or "") for a in (d[0].annots() or []))
            assert any(title == "Custom Note — Kaveri" for _, title, _ in (d.get_toc(simple=True) or []))
        finally:
            d.close()

        # Apply permanent redaction over "Ananya Iyer" on Page 2
        hits = eng.search_text("Ananya Iyer")
        assert len(hits) >= 1
        eng.redactions[1] = [RedactionBox(page_idx=1, rect=hits[0].rect)]
        applied = eng.apply_pending_redactions()
        assert applied == 1
        assert eng.redactions == {}
        assert eng.search_text("Ananya Iyer") == []
    finally:
        eng.close()


def _make_word_flow_fixture_pdf() -> bytes:
    """Build a synthetic PDF with multiple paragraphs, an embedded chart image, and a dark code box."""
    import io as _io

    from PIL import Image, ImageDraw

    # Tiny synthetic "chart" PNG (non-personal, programmatically generated)
    chart = Image.new("RGB", (220, 120), (255, 255, 255))
    draw = ImageDraw.Draw(chart)
    for x, h in ((30, 70), (70, 40), (110, 100), (150, 60), (190, 90)):
        draw.rectangle([x, 120 - h, x + 18, 120], fill=(37, 99, 235))
    chart_buf = _io.BytesIO()
    chart.save(chart_buf, format="PNG")
    chart_bytes = chart_buf.getvalue()

    doc = pymupdf.open()
    try:
        page = doc.new_page(width=595.28, height=841.89)
        page.insert_htmlbox(
            pymupdf.Rect(44, 72, 550, 160),
            "<p><b>Overview — Project Kaveri</b> by <span style='color:#2563eb'>Sneha Kulkarni</span>, "
            "Bharat Systems Lab.</p>"
            "<p>Physically, tables are stored in 8 KB pages and indexed by allocation units.</p>",
        )
        # Embedded chart image with a text caption after it (Word-Flow reading order)
        page.insert_image(
            pymupdf.Rect(44, 200, 264, 320),
            stream=chart_bytes,
        )
        page.insert_text((44, 350), "Figure 1: Quarterly allocation units", fontsize=10)
        # Dark code box (drawing with dark fill) pretending to be a code block
        page.draw_rect(pymupdf.Rect(44, 380, 540, 470), fill=(0.12, 0.13, 0.15), color=(0.12, 0.13, 0.15))
        page.insert_htmlbox(
            pymupdf.Rect(52, 388, 532, 460),
            '<p style="color:#e2e8f0;">SELECT Obj.name<br/>FROM sys.allocation_units au<br/>'
            "WHERE au.type = 1</p>",
        )
        page.insert_text((44, 500), "Reviewed by Arjun Menon, Nilgiri DevOps.", fontsize=10)
        return doc.tobytes(deflate=True, garbage=3)
    finally:
        doc.close()


def test_word_flow_story_pagination_and_redaction():
    # Long synthetic content must cascade across multiple crisp vector pages
    long_html = "<h2>Kaveri Review</h2>" + "".join(
        f"<p>Paragraph #{i}: Crisp vector Word-Flow output spanning multiple pages cleanly.</p>"
        for i in range(1, 35)
    )
    pdf_bytes = build_pdf_from_word_flow_html(long_html)
    d = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        assert len(d) >= 2
        assert "Paragraph #1:" in d[0].get_text("text")
        assert "Paragraph #34:" in d[-1].get_text("text")
    finally:
        d.close()


def test_word_flow_build_document_preserves_images_dark_boxes_and_contrast():
    eng = PDFDocumentEngine(_make_word_flow_fixture_pdf(), "kaveri-wordflow.pdf")
    try:
        wf_doc = build_word_flow_document(eng)
        assert len(wf_doc.image_resources) >= 1
        assert len(wf_doc.image_order) == len(wf_doc.image_resources)
        assert "wf_img_p0_0.png" in wf_doc.initial_html
        # Reading order: text block before its embedded chart image
        assert wf_doc.initial_html.index("Physically, tables are stored") < wf_doc.initial_html.index(
            "wf_img_p0_0.png"
        )

        rebuilt = build_pdf_from_word_flow_html(
            wf_doc.initial_html,
            page_size=eng.get_page_size(0),
            image_resources=wf_doc.image_resources,
        )
        d = pymupdf.open(stream=rebuilt, filetype="pdf")
        try:
            total_imgs = sum(len(pg.get_image_info()) for pg in d)
            assert total_imgs >= 1
            full_txt = "\n".join(pg.get_text("text") for pg in d)
            assert "allocation units" in full_txt
            assert "Sneha Kulkarni" in full_txt
            assert "SELECT Obj.name" in full_txt
            assert "sys.allocation_units" in full_txt
            # Dark code background must be painted behind the pale code block
            has_dark_box = any(
                dr.get("fill")
                and max(dr["fill"]) < 0.35
                and dr["rect"].width > 120
                for pg in d
                for dr in pg.get_drawings()
            )
            assert has_dark_box
        finally:
            d.close()
    finally:
        eng.close()

    # White ink on a white paragraph must darken automatically to stay legible
    contrast_pdf = build_pdf_from_word_flow_html(
        '<div><p><span style="color:#ffffff;">Hidden White Ink</span></p></div>'
    )
    dc = pymupdf.open(stream=contrast_pdf, filetype="pdf")
    try:
        spans = [
            sp
            for b in dc[0].get_text("dict")["blocks"]
            if b["type"] == 0
            for ln in b["lines"]
            for sp in ln["spans"]
        ]
        assert any("Hidden White Ink" in s["text"] and s["color"] != 0xFFFFFF for s in spans)
    finally:
        dc.close()


def test_plan_word_flow_edits_maps_edits_and_falls_back_on_image_change():
    eng = PDFDocumentEngine(_make_word_flow_fixture_pdf(), "kaveri-plan.pdf")
    try:
        wf_doc = build_word_flow_document(eng)
        # Baseline vs final both equal -> no pending changes
        changes = plan_word_flow_edits(wf_doc.initial_html, wf_doc.initial_html, wf_doc)
        assert changes == [] or changes is None
    finally:
        eng.close()

    # Simulate user overwriting the first anchored paragraph with two new paragraphs
    eng = PDFDocumentEngine(_make_word_flow_fixture_pdf(), "kaveri-plan2.pdf")
    try:
        wf_doc = build_word_flow_document(eng)
        # Replace the text located in the first anchor (Overview) keeping image in place
        anchor_idx = wf_doc.initial_html.find(
            "Overview" if "Overview" in wf_doc.initial_html else "Physically"
        )
        final_html = (
            wf_doc.initial_html[:anchor_idx]
            + "Replaced Paragraph One. Second New Paragraph."
            + wf_doc.initial_html[anchor_idx + 17 :]
        )
        # The image is untouched so the planner should map the edit to block 0
        changes = plan_word_flow_edits(wf_doc.initial_html, final_html, wf_doc)
        assert changes is not None
        assert len(changes) >= 1
        op, prev = changes[0]
        assert prev is None
        assert "Replaced Paragraph One." in op.new_text
        assert "Second New Paragraph." in op.new_text

        # Removing an embedded image forces fallback to full Story rebuild (None)
        broken_html = wf_doc.initial_html.replace("wf_img_p0_0.png", "removed_img.png")
        assert plan_word_flow_edits(wf_doc.initial_html, broken_html, wf_doc) is None
    finally:
        eng.close()


def test_engine_get_page_labels_reads_roman_and_prefix_labels():
    doc = pymupdf.open()
    try:
        for _ in range(4):
            doc.new_page()
        doc.set_page_labels(
            [
                {"startpage": 0, "style": "r", "firstpagenum": 1},
                {"startpage": 2, "prefix": "A-", "style": "D", "firstpagenum": 1},
            ]
        )
        raw = doc.tobytes()
    finally:
        doc.close()

    eng = PDFDocumentEngine(raw)
    try:
        assert eng.get_page_labels() == ["i", "ii", "A-1", "A-2"]
    finally:
        eng.close()


def test_engine_layers_list_and_toggle_visibility():
    doc = pymupdf.open()
    try:
        p = doc.new_page(width=200, height=200)
        oc_xref = doc.add_ocg("SecretLayer", on=True)
        p.draw_rect(pymupdf.Rect(10, 10, 100, 100), fill=(1, 0, 0), oc=oc_xref)
        raw = doc.tobytes()
    finally:
        doc.close()

    eng = PDFDocumentEngine(raw)
    try:
        layers = eng.get_layers()
        assert len(layers) == 1
        assert layers[0]["text"] == "SecretLayer" and layers[0]["on"] == 1
        rev_before = eng.get_page_render_revision(0)

        assert eng.set_layer_visible(layers[0]["number"], False) is True
        assert eng.get_layers()[0]["on"] == 0
        assert eng.get_page_render_revision(0) > rev_before

        assert eng.set_layer_visible(layers[0]["number"], True) is True
        assert eng.get_layers()[0]["on"] == 1

        # Strict argument guards (invariant: reject bool / non-int layer numbers)
        assert eng.set_layer_visible(True, False) is False  # type: ignore[arg-type]
        assert eng.set_layer_visible(-1, False) is False
        assert eng.set_layer_visible("0", False) is False  # type: ignore[arg-type]
    finally:
        eng.close()

    locked = PDFDocumentEngine(encrypt_pdf_aes256(create_sample_pdf_bytes(), "pw"), "locked.pdf")
    try:
        locked.needs_password = True
        assert locked.get_layers() == []
        assert locked.set_layer_visible(0, False) is False
    finally:
        locked.close()


def test_incremental_save_preserves_original_bytes_and_falls_back_on_redaction():
    orig = create_sample_pdf_bytes()
    eng = PDFDocumentEngine(orig)
    try:
        eng.sticky_notes.setdefault(0, []).append(StickyNote(page_idx=0, x=50, y=50, text="Append me"))
        inc_bytes, used_inc = eng.build_incremental_pdf_bytes()
        assert used_inc is True
        assert inc_bytes.startswith(orig)
        assert len(inc_bytes) > len(orig)

        reopened = PDFDocumentEngine(inc_bytes)
        try:
            assert any(n.text == "Append me" for n in reopened.sticky_notes.get(0, []))
        finally:
            reopened.close()

        # Pending true redactions require a full garbage-collected rewrite
        eng.redactions.setdefault(0, []).append(RedactionBox(page_idx=0, rect=(10, 10, 80, 40)))
        rewritten, used_inc2 = eng.build_incremental_pdf_bytes()
        assert used_inc2 is False
        assert rewritten.startswith(b"%PDF-") and len(rewritten) > 0
        doc = pymupdf.open(stream=rewritten, filetype="pdf")
        try:
            assert len(doc) == 2
        finally:
            doc.close()

        # Normal full build remains unaffected
        full_bytes = eng.build_final_pdf_bytes()
        assert full_bytes.startswith(b"%PDF-")
    finally:
        eng.close()


def test_incremental_save_falls_back_for_text_edits():
    orig = create_sample_pdf_bytes()
    eng = PDFDocumentEngine(orig)
    try:
        blocks = eng.extract_text_blocks(0)
        assert blocks
        blk = blocks[0]
        eng.set_in_place_edit(
            TextEditOp(
                edit_id="edit_inc",
                page_idx=0,
                orig_rect=blk.rect,
                target_rect=blk.rect,
                original_text=blk.plain_text,
                original_html=blk.html,
                new_text="Updated Kaveri paragraph",
                new_html="<p>Updated Kaveri paragraph</p>",
                font_family=blk.font_family,
                font_size=blk.font_size,
                color_hex=blk.color_hex,
                reflow_enabled=False,
                block_id=blk.block_id,
            )
        )
        out, used_inc = eng.build_incremental_pdf_bytes()
        assert used_inc is False
        assert out.startswith(b"%PDF-")
    finally:
        eng.close()
