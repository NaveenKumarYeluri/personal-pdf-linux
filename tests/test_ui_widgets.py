"""Headless Qt6 tests for FloatingFormatBar, InPlaceTextEditor, SidebarPanel and RibbonHeader.

Fixtures are generated programmatically; no real PDFs, signatures, or personal data.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QColorDialog,
    QInputDialog,
    QMenu,
    QPushButton,
)

from app.core.document_ops import encrypt_pdf_aes256
from app.core.models import (
    FloatingTextBox,
    InkStroke,
    RedactionBox,
    ShapeItem,
    StampItem,
    StickyNote,
    TextBlock,
    TextMarkup,
    WhiteoutBox,
)
from app.core.pdf_engine import PDFDocumentEngine, create_sample_pdf_bytes
from app.ui.floating_bar import FloatingFormatBar
from app.ui.ribbon import (
    LeftToolsRail,
    RibbonHeader,
    SelectionPropertiesBar,
    _make_swatch_icon,
    _normalize_angle_deg,
)
from app.ui.sidebar import SidebarPanel
from app.ui.text_editor import InPlaceTextEditor


@pytest.fixture(scope="module", autouse=True)
def _qapp():
    """Ensure a QApplication exists before any Qt widget is constructed."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


def _make_block(**overrides) -> TextBlock:
    base = dict(
        block_id="blk_1",
        page_idx=0,
        rect=(40.0, 40.0, 300.0, 80.0),
        plain_text="Project Kaveri review",
        html="<p>Project Kaveri review</p>",
        font_family="Liberation Sans",
        font_size=12.0,
        is_bold=False,
        is_italic=False,
        color_hex="#000000",
    )
    base.update(overrides)
    return TextBlock(**base)


class TestFloatingFormatBar:
    def test_initial_state_and_signals(self, qtbot):
        bar = FloatingFormatBar()
        qtbot.addWidget(bar)
        assert bar.objectName() == "FloatingFormatBar"
        assert bar.font_combo.count() > 0
        assert bar.size_spin.minimum() == 6 and bar.size_spin.maximum() == 96
        assert bar.chk_reflow.isChecked()
        assert not bar.isVisible()

        events: list[tuple] = []
        bar.boldToggled.connect(lambda v: events.append(("bold", v)))
        bar.italicToggled.connect(lambda v: events.append(("italic", v)))
        bar.underlineToggled.connect(lambda v: events.append(("underline", v)))
        bar.strikeToggled.connect(lambda v: events.append(("strike", v)))
        bar.alignChanged.connect(lambda a: events.append(("align", a)))
        bar.clearFormattingRequested.connect(lambda: events.append(("clear",)))
        bar.revertRequested.connect(lambda: events.append(("revert",)))
        bar.doneRequested.connect(lambda: events.append(("done",)))

        bar.btn_bold.click()
        bar.btn_italic.click()
        bar.btn_underline.click()
        bar.btn_strike.click()
        bar.btn_align_c.click()
        bar.btn_align_r.click()
        bar.btn_clear.click()
        bar.btn_revert.click()
        bar.btn_done.click()
        assert events == [
            ("bold", True),
            ("italic", True),
            ("underline", True),
            ("strike", True),
            ("align", "center"),
            ("align", "right"),
            ("clear",),
            ("revert",),
            ("done",),
        ]

    def test_sync_from_state_does_not_emit_and_updates_controls(self, qtbot):
        bar = FloatingFormatBar()
        qtbot.addWidget(bar)
        events: list[tuple] = []
        bar.boldToggled.connect(lambda v: events.append(("bold", v)))
        bar.sizeChanged.connect(lambda v: events.append(("size", v)))
        bar.alignChanged.connect(lambda a: events.append(("align", a)))
        bar.reflowToggled.connect(lambda v: events.append(("reflow", v)))

        bar.sync_from_state(
            "Liberation Sans",
            14,
            True,
            True,
            False,
            True,
            "#1e293b",
            reflow_enabled=False,
            align="center",
        )
        assert events == []
        assert bar.size_spin.value() == 14
        assert bar.btn_bold.isChecked() and bar.btn_italic.isChecked()
        assert not bar.btn_underline.isChecked() and bar.btn_strike.isChecked()
        assert bar.btn_align_c.isChecked() and not bar.btn_align_l.isChecked()
        assert not bar.chk_reflow.isChecked()
        assert "#1e293b" in bar.btn_color.styleSheet()

    def test_dark_and_light_color_preview_contrast(self, qtbot):
        bar = FloatingFormatBar()
        qtbot.addWidget(bar)
        bar.set_color_preview("#ffffff")
        css_light = bar.btn_color.styleSheet()
        assert "#334155" in css_light and "#ffffff" in css_light
        bar.set_color_preview("#1e293b")
        css_dark = bar.btn_color.styleSheet()
        assert "#334155" not in css_dark and "#1e293b" in css_dark
        bar.set_color_preview("not-a-color")
        assert "#000000" in bar.btn_color.styleSheet()

    def test_pick_color_falls_back_to_black_on_invalid_hex(self, qtbot, monkeypatch):
        seen: list[QColor] = []
        monkeypatch.setattr(
            QColorDialog,
            "getColor",
            staticmethod(lambda initial, *a, **kw: (seen.append(initial), QColor())[1]),
        )
        bar = FloatingFormatBar()
        qtbot.addWidget(bar)
        bar._current_color = "not-a-color"
        bar._pick_color()
        assert len(seen) == 1
        assert seen[0].isValid() and seen[0].name() == "#000000"

    def test_pick_color_emits_valid_choice(self, qtbot, monkeypatch):
        monkeypatch.setattr(
            QColorDialog,
            "getColor",
            staticmethod(lambda *a, **kw: QColor("#2563eb")),
        )
        bar = FloatingFormatBar()
        qtbot.addWidget(bar)
        emitted: list[str] = []
        bar.colorChanged.connect(emitted.append)
        bar._pick_color()
        assert emitted == ["#2563eb"]
        assert "#2563eb" in bar.btn_color.styleSheet()

    def test_set_reflow_visible(self, qtbot):
        bar = FloatingFormatBar()
        qtbot.addWidget(bar)
        bar.show()
        bar.set_reflow_visible(False)
        assert not bar.chk_reflow.isVisible()
        bar.set_reflow_visible(True)
        assert bar.chk_reflow.isVisible()


class TestInPlaceTextEditor:
    def test_initial_state_and_zoom_scaled_font(self, qtbot):
        blk = _make_block()
        ed = InPlaceTextEditor(blk, zoom=1.5)
        qtbot.addWidget(ed)
        assert not ed.has_user_changes()
        assert ed.reflow_enabled is True
        assert ed.toPlainText() == "Project Kaveri review"
        assert abs(ed.font().pointSizeF() - 18.0) < 0.6
        assert ed.verticalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
        assert ed._history_idx == 0 and len(ed._history) == 1

    def test_short_hex_and_light_text_background_contrast(self, qtbot):
        white = InPlaceTextEditor(_make_block(color_hex="#fff"), zoom=1.0)
        qtbot.addWidget(white)
        assert "background-color: #333333;" in white.styleSheet()

        chip = InPlaceTextEditor(
            _make_block(html='<p style="background-color:#123;color:#fff;">Dark chip</p>', color_hex="#fff"),
            zoom=1.0,
        )
        qtbot.addWidget(chip)
        assert "background-color: #123;" in chip.styleSheet()

    def test_typing_coalesces_history_and_supports_undo_redo(self, qtbot):
        ed = InPlaceTextEditor(_make_block(), zoom=1.0)
        qtbot.addWidget(ed)
        ed.show()
        ed.setFocus()
        ed.moveCursor(QTextCursor.End)
        QTest.keyClicks(ed, "abc")
        QApplication.processEvents()
        assert ed.has_user_changes()
        # Typing run is coalesced into a single undo step plus the initial snapshot
        assert len(ed._history) == 2
        ed.undo()
        assert ed.toPlainText() == "Project Kaveri review"
        ed.redo()
        assert ed.toPlainText() == "Project Kaveri reviewabc"

    def test_partial_formatting_preserves_block_defaults(self, qtbot):
        blk = _make_block()
        ed = InPlaceTextEditor(blk, zoom=1.0)
        qtbot.addWidget(ed)
        cur = ed.textCursor()
        cur.setPosition(0)
        cur.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, 7)
        ed.setTextCursor(cur)
        ed.set_font_size_pt(22)
        ed.set_text_color("#dc2626")
        assert blk.font_size == 12.0
        assert blk.color_hex == "#000000"
        state = ed.current_format_state()
        assert state["size_pt"] == 22 and state["color"] == "#dc2626"

    def test_select_all_then_format_updates_block_defaults(self, qtbot):
        blk = _make_block()
        ed = InPlaceTextEditor(blk, zoom=1.0)
        qtbot.addWidget(ed)
        ed.selectAll()
        ed.set_font_family("Noto Sans")
        ed.set_font_size_pt(18)
        ed.set_text_color("#2563eb")
        assert blk.font_family == "Noto Sans"
        assert blk.font_size == 18.0
        assert blk.color_hex == "#2563eb"
        ed.clear_formatting()
        assert blk.font_family == "Liberation Sans"
        assert blk.font_size == 12.0
        assert blk.color_hex == "#000000"
        assert ed.current_format_state()["bold"] is False

    def test_toggle_styles_and_alignment_state(self, qtbot):
        blk = _make_block()
        ed = InPlaceTextEditor(blk, zoom=1.0)
        qtbot.addWidget(ed)
        ed.selectAll()
        ed.toggle_bold()
        ed.toggle_italic()
        ed.toggle_underline()
        ed.toggle_strike()
        state = ed.current_format_state()
        assert state["bold"] and state["italic"] and state["underline"] and state["strike"]
        ed.toggle_bold(False)
        assert ed.current_format_state()["bold"] is False

        ed.set_alignment("center")
        assert blk.align == "center"
        assert ed.current_format_state()["align"] == "center"
        ed.set_alignment("right")
        assert ed.current_format_state()["align"] == "right"

    def test_multiline_alignment_requires_selection(self, qtbot):
        blk = _make_block()
        ed = InPlaceTextEditor(blk, zoom=1.0)
        qtbot.addWidget(ed)
        ed.setFocus()
        ed.selectAll()
        QTest.keyClicks(ed, "Line one")
        QTest.keyClick(ed, Qt.Key_Return)
        QTest.keyClicks(ed, "Line two")
        assert ed.document().blockCount() == 2
        ed.set_alignment("center")  # cursor-only in block 2 -> not whole-block
        assert blk.align == "left"
        ed.selectAll()
        ed.set_alignment("right")
        assert blk.align == "right"

    def test_keyboard_shortcuts_and_escape_revert(self, qtbot):
        ed = InPlaceTextEditor(_make_block(), zoom=1.0)
        qtbot.addWidget(ed)
        ed.show()
        ed.setFocus()
        events: list[str] = []
        ed.commitRequested.connect(lambda _w: events.append("commit"))
        ed.revertRequested.connect(lambda _w: events.append("revert"))
        QTest.keyClick(ed, Qt.Key_Return, Qt.ControlModifier)
        QTest.keyClick(ed, Qt.Key_Escape)
        assert events == ["commit", "revert"]

        ed.selectAll()
        QTest.keyClick(ed, Qt.Key_B, Qt.ControlModifier)
        assert ed.current_format_state()["bold"] is True
        QTest.keyClick(ed, Qt.Key_I, Qt.ControlModifier)
        assert ed.current_format_state()["italic"] is True

    def test_scoped_ctrl_a_selects_document(self, qtbot):
        ed = InPlaceTextEditor(_make_block(), zoom=1.0)
        qtbot.addWidget(ed)
        ed.show()
        ed.setFocus()
        cursor_before = ed.textCursor().position()
        QTest.keyClick(ed, Qt.Key_A, Qt.ControlModifier)
        assert ed.textCursor().hasSelection()
        assert ed.textCursor().selectionStart() == 0
        assert cursor_before >= 0

    def test_auto_grow_height_and_height_signal(self, qtbot):
        blk = _make_block(rect=(40.0, 40.0, 300.0, 52.0))
        ed = InPlaceTextEditor(blk, zoom=1.0)
        qtbot.addWidget(ed)
        ed.show()
        seen: list[int] = []
        ed.heightChanged.connect(seen.append)
        ed.setFixedHeight(20)
        ed._on_contents_changed()
        assert ed.height() >= 24
        assert seen and seen[-1] == ed.height()

    def test_sync_zoom_rescales_font_and_geometry(self, qtbot):
        blk = _make_block(rect=(40.0, 40.0, 300.0, 80.0))
        ed = InPlaceTextEditor(blk, zoom=1.0)
        qtbot.addWidget(ed)
        ed.show()
        ed.sync_zoom(2.0)
        assert abs(ed.font().pointSizeF() - 24.0) < 0.6
        assert ed.geometry().x() == int(40 * 2.0) - 2
        assert ed.geometry().width() >= int((300 - 40) * 2.0) + 8
        assert not ed.has_user_changes()

    def test_export_unscaled_html_restores_pdf_points(self, qtbot):
        ed = InPlaceTextEditor(_make_block(), zoom=2.0)
        qtbot.addWidget(ed)
        html = ed.export_unscaled_html()
        assert "font-size:12.0pt" in html


class TestSidebarPanel:
    def test_action_buttons_sync_with_open_and_locked_documents(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        assert not sb.btn_add_bookmark.isEnabled()
        assert not sb.btn_refresh_annots.isEnabled()

        locked = PDFDocumentEngine(encrypt_pdf_aes256(create_sample_pdf_bytes(), "pw"), "locked.pdf")
        sb.set_engine(locked)
        assert locked.needs_password
        assert not sb.btn_add_bookmark.isEnabled()
        assert not sb.btn_refresh_annots.isEnabled()

        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng)
        assert sb.btn_add_bookmark.isEnabled() and sb.btn_refresh_annots.isEnabled()
        assert sb.outline_filter.isEnabled() and sb.annot_filter.isEnabled()
        assert sb.annot_type_filter.isEnabled()

        sb.set_engine(None)
        assert not sb.btn_add_bookmark.isEnabled()
        eng.close()
        locked.close()

    def test_tabs_show_outline_and_notes_counts(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng)
        assert sb.tabs.tabText(0).startswith("Pages (")
        assert sb.tabs.tabText(1).startswith("Outline (")
        assert sb.tabs.tabText(2) == "Notes"

        sb.refresh_outline()
        sb.refresh_annotations()
        assert sb.tabs.tabText(1) == "Outline (3)"
        assert sb.tabs.tabText(2) == "Notes"

        eng.sticky_notes[0] = [
            StickyNote(page_idx=0, x=50.0, y=50.0, text="Check the Kaveri figure"),
            StickyNote(page_idx=0, x=90.0, y=90.0, text="Locked note", locked=True),
        ]
        sb.refresh_annotations()
        assert sb.tabs.tabText(2) == "Notes (2)"
        texts = [sb.annot_list.item(i).text() for i in range(sb.annot_list.count())]
        assert any("Check the Kaveri figure" in t for t in texts)
        assert any("🔒" in t for t in texts)

        sb.set_engine(None)
        assert sb.tabs.tabText(1) == "Outline"
        assert sb.tabs.tabText(2) == "Notes"
        eng.close()

    def test_layers_tab_lists_ocg_and_emits_toggle(self, qtbot):
        import pymupdf

        doc = pymupdf.open()
        try:
            p = doc.new_page(width=200, height=200)
            oc = doc.add_ocg("AnnotationsLayer", on=True)
            p.draw_rect(pymupdf.Rect(20, 20, 120, 120), fill=(0, 0, 1), oc=oc)
            raw = doc.tobytes()
        finally:
            doc.close()

        sb = SidebarPanel()
        qtbot.addWidget(sb)
        events: list[tuple[int, bool]] = []
        sb.layerToggled.connect(lambda num, vis: events.append((num, vis)))
        eng = PDFDocumentEngine(raw, "layers.pdf")
        sb.layerToggled.connect(eng.set_layer_visible)
        sb.set_engine(eng)
        assert sb.tabs.tabText(3) == "Layers (1)"
        assert len(events) == 0  # populating the list must not emit toggles
        item = sb.layers_list.item(0)
        assert item.text() == "AnnotationsLayer"
        assert item.checkState() == Qt.Checked

        item.setCheckState(Qt.Unchecked)
        assert len(events) == 1 and events[0][1] is False
        assert eng.get_layers()[0]["on"] == 0

        item.setCheckState(Qt.Checked)
        assert len(events) == 2 and events[1][1] is True
        assert eng.get_layers()[0]["on"] == 1
        sb.refresh_layers()
        assert sb.layers_list.item(0).checkState() == Qt.Checked
        assert len(events) == 2

        sb.set_engine(None)
        assert sb.tabs.tabText(3) == "Layers"
        assert sb.layers_list.count() == 0
        eng.close()

    def test_layers_tab_shows_empty_placeholder(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng)
        assert sb.tabs.tabText(3) == "Layers"
        assert sb.layers_list.count() == 1
        assert sb.layers_list.item(0).text() == "No layers in document"
        assert sb.layers_list.item(0).flags() == Qt.NoItemFlags
        sb.set_engine(None)
        eng.close()

    def test_outline_items_have_full_title_tooltips_and_filters(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng)
        eng.custom_bookmarks.append(("Overview — Project Kaveri", 0))
        sb.refresh_outline()
        item = sb.outline_list.item(0)
        assert item.toolTip() == "Overview — Project Kaveri — Page 1 (Bookmark)"
        assert item.data(Qt.UserRole + 1) == 0

        assert sb._filter_list_widget(sb.outline_list, "reflow", sb.outline_filter) == (1, 4)
        assert sb.outline_filter.toolTip() == "Showing 1 of 4 item(s)"
        assert sb._filter_list_widget(sb.outline_list, "", sb.outline_filter) == (4, 4)
        assert sb.outline_filter.toolTip() == ""
        eng.close()

    def test_filter_list_widget_guards_non_string_query(self, qtbot):
        from PySide6.QtWidgets import QListWidget

        lw = QListWidget()
        qtbot.addWidget(lw)
        lw.addItems(["Alpha", "Beta"])
        for bad in (None, 123, ["a"]):
            SidebarPanel._filter_list_widget(lw, bad)  # type: ignore[arg-type]
            assert not lw.item(0).isHidden() and not lw.item(1).isHidden()
        SidebarPanel._filter_list_widget(lw, "alp")
        assert not lw.item(0).isHidden() and lw.item(1).isHidden()

    def test_thumbnail_tooltips_show_page_dimensions_and_label(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.resize(235, 600)
        sb.show()
        sb.set_engine(eng)
        QApplication.processEvents()
        assert sb.thumb_list.count() == eng.page_count
        tip0 = sb.thumb_list.item(0).toolTip()
        assert tip0.startswith("Page 1 — ")
        assert tip0.endswith(" pt")
        assert sb.tabs.tabText(0) == "Pages (2)"
        assert len(sb._rendered_thumbs) >= 1
        eng.close()

    def test_refresh_thumbnail_lazy_then_renders_when_visible(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng)  # hidden -> thumbnails deferred
        assert sb._thumbs_dirty is True
        assert sb.thumb_list.count() == 0
        sb.resize(235, 600)
        sb.show()
        QApplication.processEvents()
        assert sb._thumbs_dirty is False
        assert sb.thumb_list.count() == eng.page_count
        assert 0 in sb._rendered_thumbs
        eng.close()

    def test_refresh_annotations_guards_locked_document(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(encrypt_pdf_aes256(create_sample_pdf_bytes(), "pw"), "locked.pdf")
        eng.sticky_notes[0] = [StickyNote(page_idx=0, x=10.0, y=10.0, text="Hidden")]
        sb.set_engine(eng)
        sb.refresh_annotations()
        assert sb.annot_list.count() == 0
        assert sb.tabs.tabText(2) == "Notes"
        eng.close()

    def test_thumbnail_delete_shortcut_and_last_page_guard(self, qtbot, monkeypatch):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.resize(235, 600)
        sb.show()
        sb.set_engine(eng)
        QApplication.processEvents()
        actions: list[tuple] = []
        sb.pageActionRequested.connect(lambda a, p: actions.append((a, p)))

        sb.thumb_list.setCurrentRow(1)
        sb._delete_selected_thumbnail()
        assert actions == [("delete", 1)]

        single = PDFDocumentEngine(b"", "empty.pdf")
        sb.set_engine(single)
        actions.clear()
        sb._delete_selected_thumbnail()
        assert actions == []
        eng.close()
        single.close()

    def test_bookmark_add_rename_delete_and_signals(self, qtbot, monkeypatch):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng, current_page=0)
        events: list[tuple] = []
        sb.bookmarkAdded.connect(lambda t, p: events.append(("add", t, p)))
        sb.bookmarkRenamed.connect(lambda o, n, p: events.append(("ren", o, n, p)))
        sb.bookmarkRemoved.connect(lambda t, p: events.append(("rm", t, p)))
        sb.pageSelected.connect(lambda p: events.append(("page", p)))
        sb.pageActionRequested.connect(lambda a, p: events.append(("action", a, p)))

        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **kw: ("Chapter One", True)))
        sb._on_add_bookmark()
        assert eng.custom_bookmarks == [("Chapter One", 0)]
        assert events[-1] == ("add", "Chapter One", 0)

        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **kw: ("Chapter One Revised", True)))
        assert sb._rename_bookmark_at(0) is True
        assert eng.custom_bookmarks == [("Chapter One Revised", 0)]
        assert events[-1] == ("ren", "Chapter One", "Chapter One Revised", 0)

        # Same name / cancelled rename are no-ops
        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **kw: ("Chapter One Revised", True)))
        assert sb._rename_bookmark_at(0) is False
        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **kw: ("Other", False)))
        assert sb._rename_bookmark_at(0) is False

        assert sb._delete_bookmark_at(0) is True
        assert eng.custom_bookmarks == []
        assert events[-1] == ("rm", "Chapter One Revised", 0)
        assert sb._delete_bookmark_at(0) is False

        # Clicking an outline item jumps to its page
        eng.custom_bookmarks.append(("Page Two Note", 1))
        sb.refresh_outline()
        sb._on_outline_clicked(sb.outline_list.item(0))
        assert events[-1] == ("page", 1)
        eng.close()

    def test_outline_context_menu_rename_and_delete(self, qtbot, monkeypatch):
        class _FakeMenu(QMenu):
            pick = "Rename Bookmark..."

            def exec(self, *a, **kw):
                for act in self.actions():
                    if act.text() == self.pick:
                        return act
                return None

        monkeypatch.setattr("app.ui.sidebar.QMenu", _FakeMenu)
        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **kw: ("Renamed", True)))
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        sb.resize(235, 600)
        sb.show()
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        eng.custom_bookmarks.append(("Draft", 1))
        sb.set_engine(eng)
        rect = sb.outline_list.visualItemRect(sb.outline_list.item(0))
        sb._on_outline_context_menu(rect.center())
        assert eng.custom_bookmarks == [("Renamed", 1)]

        _FakeMenu.pick = "Delete Bookmark"
        sb._on_outline_context_menu(rect.center())
        assert eng.custom_bookmarks == []
        eng.close()

    def test_annotation_click_emits_jump_with_rect(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        eng.stamps[0] = [StampItem(page_idx=0, kind="stamp", rect=(50.0, 50.0, 120.0, 90.0), text="APPROVED")]
        eng.sticky_notes[0] = [StickyNote(page_idx=0, x=30.0, y=40.0, text="Note text")]
        sb.set_engine(eng)
        jumps: list[tuple] = []
        sb.annotationJumpRequested.connect(lambda p, r: jumps.append((p, r)))
        sb._on_annot_clicked(sb.annot_list.item(0))
        sb._on_annot_clicked(sb.annot_list.item(1))
        assert jumps[0] == (0, (30.0 - 16.0, 40.0 - 16.0, 30.0 + 16.0, 40.0 + 16.0))
        assert jumps[1] == (0, (50.0, 50.0, 120.0, 90.0))
        eng.close()

    def test_annot_list_delete_skips_locked_and_delete_key_emits(self, qtbot, monkeypatch):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        eng.sticky_notes[0] = [StickyNote(page_idx=0, x=30.0, y=40.0, text="Unlocked note", locked=False)]
        eng.stamps[0] = [
            StampItem(page_idx=0, kind="stamp", rect=(50.0, 50.0, 120.0, 90.0), text="LOCKED", locked=True)
        ]
        sb.set_engine(eng)
        deleted: list[tuple] = []
        sb.annotationDeleteRequested.connect(lambda p, k, payload: deleted.append((p, k, payload)))
        # Row 0 = unlocked note, row 1 = locked stamp
        sb.annot_list.setCurrentRow(0)
        sb._delete_selected_annotation()
        assert len(deleted) == 1 and deleted[0][1] == "note"
        sb.annot_list.setCurrentRow(1)
        sb._delete_selected_annotation()
        assert len(deleted) == 1

        # The Delete shortcut exists on the list widget and is wired to the handler
        from PySide6.QtGui import QShortcut

        shortcuts = [
            sc for sc in sb.annot_list.findChildren(QShortcut) if sc.key().toString() in ("Del", "Delete")
        ]
        assert len(shortcuts) == 1
        assert SidebarPanel._can_delete_annotation("note", StickyNote(page_idx=0, x=1, y=1, locked=True)) is False
        assert SidebarPanel._can_delete_annotation("shape", ShapeItem(page_idx=0, shape_type="rect", rect=(0, 0, 1, 1)))
        assert SidebarPanel._can_delete_annotation("", None) is False
        eng.close()

    def test_notes_context_menu_copies_note_text(self, qtbot, monkeypatch):
        class _FakeMenu(QMenu):
            def exec(self, *a, **kw):
                for act in self.actions():
                    if act.text() == "Copy Text":
                        return act
                return None

        monkeypatch.setattr("app.ui.sidebar.QMenu", _FakeMenu)
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        sb.resize(235, 600)
        sb.show()
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        eng.sticky_notes[0] = [StickyNote(page_idx=0, x=50.0, y=50.0, text="Important review note")]
        sb.set_engine(eng)
        rect = sb.annot_list.visualItemRect(sb.annot_list.item(0))
        sb._on_annot_context_menu(rect.center())
        assert QApplication.clipboard().text() == "Important review note"
        eng.close()

    def test_thumbnail_context_menu_emits_page_actions(self, qtbot, monkeypatch):
        class _FakeMenu(QMenu):
            pick = "Rotate 90° CW"

            def exec(self, *a, **kw):
                for act in self.actions():
                    if act.text() == self.pick:
                        return act
                return None

        monkeypatch.setattr("app.ui.sidebar.QMenu", _FakeMenu)
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        sb.resize(235, 600)
        sb.show()
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng)
        actions: list[tuple] = []
        sb.pageActionRequested.connect(lambda a, p: actions.append((a, p)))
        rect = sb.thumb_list.visualItemRect(sb.thumb_list.item(1))
        sb._on_thumb_context_menu(rect.center())
        assert actions == [("rotate_cw", 1)]
        for label, expected in (
            ("Rotate 90° CCW", "rotate_ccw"),
            ("Insert Blank Page After", "insert_blank_after"),
            ("Duplicate Page", "duplicate"),
            ("Delete Page", "delete"),
        ):
            _FakeMenu.pick = label
            sb._on_thumb_context_menu(rect.center())
            assert actions[-1] == (expected, 1)
        eng.close()

    def test_rotation_normalizes_and_refreshes_thumbnails(self, qtbot):
        sb = SidebarPanel()
        qtbot.addWidget(sb)
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        sb.set_engine(eng, rotation=450)
        assert sb._rotation == 90
        sb.set_rotation(450)  # unchanged
        assert sb._rotation == 90
        sb.set_rotation(0)
        assert sb._rotation == 0
        eng.close()


class TestRibbonHeader:
    EXPECTED_GROUPS = {
        "edit": [
            ("TEXT", ["Edit Text", "Add Text"]),
            ("MASK", ["Whiteout"]),
            ("INSERT & FLOW", ["Insert Image", "Word-Flow Editor"]),
            ("PAGE OVERLAYS", ["Watermark", "Bates Numbers"]),
        ],
        "annotate": [
            ("CURSOR", ["Select"]),
            ("FREEHAND", ["Pen", "Highlight"]),
            ("TEXT MARKUP", ["Underline", "Strike", "Note"]),
            ("SHAPES", ["Rect", "Circle", "Line", "Arrow"]),
            ("ERASE", ["Eraser"]),
            ("STAMPS", []),
            ("TOOL STYLE", ["Color"]),
        ],
        "organize": [
            ("PAGE VIEW", ["Visual Page Grid"]),
            ("CURRENT PAGE", ["+ Blank Page", "Rotate 90° CW"]),
            ("DOCUMENT", ["Combine PDFs", "Split PDF"]),
        ],
        "forms": [
            ("SIGNATURE", ["Place Signature"]),
            ("FORM DATA", ["Flatten Forms"]),
        ],
        "protect": [
            ("SECURITY", ["Encrypt (AES-256)"]),
            ("REDACTION", ["Redact Area"]),
        ],
        "export": [
            ("IMAGES", ["Export Page (PNG)", "Export All Pages"]),
            ("TEXT", ["Extract Text (TXT)"]),
        ],
    }

    def test_context_groups_preserve_windows_labels(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.show()
        for mode, spec in self.EXPECTED_GROUPS.items():
            ribbon.set_mode(mode)
            groups = ribbon.context_groups()
            actual = [(g.title, [b.text() for b in g.findChildren(QPushButton)]) for g in groups]
            assert actual == spec, mode
            assert ribbon.context_bar.isVisible()
            assert ribbon.context_bar.height() == 50
        ribbon.set_mode("view")
        assert ribbon.context_groups() == []
        assert not ribbon.context_bar.isVisible()

    def test_top_bar_dimensions_and_initial_doc_state(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        assert ribbon.top_bar.height() == 44
        assert not ribbon.btn_save.isEnabled()
        assert not ribbon.btn_print.isEnabled()
        assert not ribbon.btn_undo.isEnabled()
        assert not ribbon.btn_redo.isEnabled()
        for w in (
            ribbon.page_input,
            ribbon.btn_zoom_out,
            ribbon.btn_zoom_mode,
            ribbon.btn_zoom_in,
            ribbon.btn_rotate,
            ribbon.search_input,
            ribbon.btn_search_prev,
            ribbon.btn_search_next,
        ):
            assert not w.isEnabled()
        ribbon.update_doc_action_state(has_doc=True, can_undo=True, can_redo=False)
        assert ribbon.btn_save.isEnabled() and ribbon.btn_print.isEnabled()
        assert ribbon.btn_undo.isEnabled() and not ribbon.btn_redo.isEnabled()
        assert all(a.isEnabled() for a in ribbon._doc_menu_actions)

    def test_update_page_info_clamps_prev_next_buttons(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.update_page_info(5, 1)
        assert ribbon.page_input.text() == "1"
        assert ribbon.lbl_page_total.text() == "/ 1"
        assert not ribbon.btn_prev.isEnabled()
        assert not ribbon.btn_next.isEnabled()

        ribbon.update_page_info(-3, 2)
        assert ribbon.page_input.text() == "1"
        assert not ribbon.btn_prev.isEnabled()
        assert ribbon.btn_next.isEnabled()

        ribbon.update_page_info(1, 2)
        assert ribbon.page_input.text() == "2"
        assert ribbon.btn_prev.isEnabled()
        assert not ribbon.btn_next.isEnabled()

    def test_page_input_commit_and_escape_restore(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.show()
        ribbon.update_doc_action_state(has_doc=True, can_undo=False, can_redo=False)
        ribbon.update_page_info(0, 5)
        jumps: list[int] = []
        ribbon.pageJumpRequested.connect(jumps.append)

        ribbon.page_input.setText("3")
        QTest.keyClick(ribbon.page_input, Qt.Key_Return)
        assert jumps == [2]
        assert ribbon.page_input.text() == "3"

        ribbon.page_input.setText("99")
        QTest.keyClick(ribbon.page_input, Qt.Key_Return)
        assert jumps[-1] == 4
        assert ribbon.page_input.text() == "5"

        ribbon.page_input.setText("not-a-number")
        ribbon._commit_page_input()
        assert ribbon.page_input.text() == "1"

        ribbon.page_input.setText("4")
        QTest.keyClick(ribbon.page_input, Qt.Key_Escape)
        assert ribbon.page_input.text() == "1"
        assert len(jumps) == 2

    def test_zoom_menu_pill_actions_update_label(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        emitted: list[str] = []
        ribbon.zoomModeChanged.connect(emitted.append)
        assert ribbon.btn_zoom_mode.text() == "Fit Width"
        assert set(ribbon._zoom_actions) == {
            "Fit Width",
            "Fit Page",
            "75%",
            "100%",
            "125%",
            "150%",
            "200%",
            "300%",
        }
        ribbon._zoom_actions["150%"].trigger()
        assert ribbon.btn_zoom_mode.text() == "150%"
        assert ribbon._zoom_actions["150%"].isChecked()
        assert not ribbon._zoom_actions["Fit Width"].isChecked()
        assert emitted == ["150%"]
        ribbon.set_zoom_label("Fit Page")
        assert ribbon.btn_zoom_mode.text() == "Fit Page"
        assert ribbon._zoom_actions["Fit Page"].isChecked()
        assert emitted == ["150%"]

    def test_search_debounce_and_flush(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        searches: list[str] = []
        ribbon.searchChanged.connect(searches.append)
        # Programmatic setText bypasses debounce and emits immediately
        ribbon.search_input.setText("Heap")
        assert searches == ["Heap"]
        # Interactive typing starts the debounce timer
        ribbon._on_search_text_edited("Heap")
        assert ribbon._search_timer.isActive()
        assert ribbon.flush_pending_search() is True
        assert searches == ["Heap", "Heap"]
        assert not ribbon._search_timer.isActive()
        assert ribbon.flush_pending_search() is False
        assert len(searches) == 2

    def test_search_enter_emits_forward_or_backward(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.show()
        results: list[bool] = []
        ribbon.searchReturnPressed.connect(results.append)
        QTest.keyClick(ribbon.search_input, Qt.Key_Return)
        QTest.keyClick(ribbon.search_input, Qt.Key_Return, Qt.ShiftModifier)
        assert results == [False, True]

    def test_search_escape_clears_and_emits(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.show()
        cleared: list[bool] = []
        ribbon.searchCleared.connect(lambda: cleared.append(True))
        ribbon.search_input.setText("Kaveri")
        QTest.keyClick(ribbon.search_input, Qt.Key_Escape)
        assert ribbon.search_input.text() == ""
        assert cleared

    def test_search_prev_next_flush_then_emit(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        results: list[str] = []
        ribbon.searchChanged.connect(lambda t: results.append(f"search:{t}"))
        ribbon.searchPrevClicked.connect(lambda: results.append("prev"))
        ribbon.searchNextClicked.connect(lambda: results.append("next"))
        ribbon.search_input.setText("Fund")
        results.clear()
        ribbon._on_search_text_edited("Fund")
        # First click flushes the pending debounced search instead of moving
        ribbon._on_search_prev_clicked()
        assert results == ["search:Fund"]
        ribbon._on_search_prev_clicked()
        assert results[-1] == "prev"
        ribbon._on_search_next_clicked()
        assert results[-1] == "next"

    def test_recent_files_menu_escapes_ampersands_and_clears(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        clicked: list[str] = []
        cleared: list[bool] = []
        ribbon.recentFileClicked.connect(clicked.append)
        ribbon.clearRecentClicked.connect(lambda: cleared.append(True))
        ribbon.update_recent_files([])
        acts = ribbon.recent_menu.actions()
        assert len(acts) == 1 and acts[0].text() == "No recent files" and not acts[0].isEnabled()

        ribbon.update_recent_files(["/tmp/Notes & Plans.pdf", "/tmp/Review.pdf"])
        acts = ribbon.recent_menu.actions()
        assert acts[0].text() == "/tmp/Notes && Plans.pdf"
        acts[0].trigger()
        assert clicked == ["/tmp/Notes & Plans.pdf"]
        acts[-1].trigger()
        assert acts[-1].text() == "Clear Recent Files"
        assert cleared == [True]

    def test_theme_menu_and_accent_actions_sync(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        accents: list[tuple[str, str]] = []
        ribbon.accentChanged.connect(lambda c, h: accents.append((c, h)))
        ribbon.sync_theme_menu(True, "#2563eB")
        assert ribbon.act_theme.isChecked()
        assert ribbon._accent_actions["#2563eb"].isChecked()
        ribbon._accent_actions["#059669"].trigger()
        assert accents == [("#059669", "#047857")]
        ribbon.sync_theme_menu(False, "#059669")
        assert not ribbon.act_theme.isChecked()
        assert ribbon._accent_actions["#059669"].isChecked()

    def test_refresh_icon_theme_updates_tool_buttons(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.refresh_icon_theme(True)
        assert ribbon._icon_color == "#e2e8f0"
        assert not ribbon.btn_open.icon().isNull()
        ribbon.refresh_icon_theme(False)
        assert ribbon._icon_color == "#334155"

    def test_active_tool_indicator_and_tool_action_payloads(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.set_mode("annotate")
        ribbon.set_active_tool_indicator("highlighter")
        assert ribbon._mode_tool_buttons["highlighter"].isChecked()
        assert not ribbon._mode_tool_buttons["pen"].isChecked()
        ribbon.set_active_tool_indicator("unknown_tool")
        assert not any(b.isChecked() for b in ribbon._mode_tool_buttons.values())

        events: list[tuple] = []
        ribbon.toolAction.connect(lambda a, d: events.append((a, d)))
        ribbon._mode_tool_buttons["select"].click()
        assert events[-1] == ("tool:select", {})

        ribbon.set_mode("export")
        btn = next(b for b in ribbon.context_bar.findChildren(QPushButton) if b.text() == "Export All Pages")
        btn.click()
        assert events[-1] == ("export_all_png", {})

    def test_set_width_and_color_indicators_sync_combos(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        events: list[tuple] = []
        ribbon.toolAction.connect(lambda a, d: events.append((a, d)))

        ribbon.set_width_indicator(8.0)
        ribbon.set_color_indicator("#2563eb")
        ribbon.set_mode("annotate")
        assert ribbon._width_combo is not None and ribbon._color_btn is not None
        assert abs(ribbon._width_combo.currentData() - 8.0) < 1e-6
        idx_before = ribbon._width_combo.currentIndex()
        ribbon.set_width_indicator(14.0)
        assert ribbon._width_combo.currentIndex() != idx_before
        assert abs(ribbon._width_combo.currentData() - 14.0) < 1e-6
        ribbon._width_combo.setCurrentIndex(idx_before)
        assert events[-1][0] == "set_width"

        ribbon._color_btn.click()
        assert events[-1] == ("pick_color", {})

        # Switching modes clears stale widget references safely
        ribbon.set_mode("organize")
        ribbon.set_width_indicator(3.0)
        ribbon.set_color_indicator("#ef4444")
        assert ribbon._width_combo is None and ribbon._color_btn is None

    def test_stamp_combo_emits_place_stamp_and_resets(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        events: list[tuple] = []
        ribbon.toolAction.connect(lambda a, d: events.append((a, d)))
        ribbon.set_mode("annotate")
        combo = next(
            w for w in ribbon.context_bar.findChildren(type(ribbon._width_combo)) if w.itemText(1) == "APPROVED"
        )
        combo.setCurrentText("APPROVED")
        assert events == [("place_stamp", {"label": "APPROVED"})]
        assert combo.currentIndex() == 0
        combo.setCurrentText("Custom...")
        assert events[-1] == ("place_stamp", {"label": "Custom..."})

    def test_clear_dynamic_tools_hides_old_widgets(self, qtbot):
        ribbon = RibbonHeader()
        qtbot.addWidget(ribbon)
        ribbon.set_mode("edit")
        assert ribbon.context_groups()
        ribbon.set_mode("view")
        assert ribbon.context_groups() == []
        assert ribbon.dynamic_layout.count() == 0


class TestRibbonHelpers:
    def test_normalize_angle_deg_guards_invalid_values(self):
        for bad in (None, True, False, "bad", float("nan"), float("inf"), float("-inf")):
            assert _normalize_angle_deg(bad) == 0  # type: ignore[arg-type]
        assert _normalize_angle_deg(180) == 180
        assert _normalize_angle_deg(-180) == -180
        assert _normalize_angle_deg(270) == -90
        assert _normalize_angle_deg(450) == 90
        assert _normalize_angle_deg(181) == -179

    def test_make_swatch_icon_falls_back_to_black_on_invalid_color(self):
        icon = _make_swatch_icon("not-a-color", size=12)
        img = icon.pixmap(12, 12).toImage()
        center = img.pixelColor(6, 6)
        assert center.alpha() > 200
        assert center.red() == 0 and center.green() == 0 and center.blue() == 0

    def test_make_swatch_icon_uses_valid_color(self):
        icon = _make_swatch_icon("#2563eb", size=12)
        center = icon.pixmap(12, 12).toImage().pixelColor(6, 6)
        assert (center.red(), center.green(), center.blue()) == (0x25, 0x63, 0xEB)

    def test_safe_qcolor_handles_qcolor_and_non_string_inputs(self):
        from PySide6.QtGui import QColor
        from app.ui.ribbon import _safe_qcolor

        assert _safe_qcolor("#2563eb").name() == "#2563eb"
        assert _safe_qcolor("not-a-color").name() == "#000000"
        assert _safe_qcolor("").name() == "#000000"
        assert _safe_qcolor(None).name() == "#000000"
        assert _safe_qcolor(123).name() == "#000000"
        assert _safe_qcolor(QColor("#2563eb")).name() == "#2563eb"
        invalid = QColor()
        assert not invalid.isValid()
        assert _safe_qcolor(invalid).name() == "#000000"


class TestSelectionPropertiesBar:
    def test_pick_color_guards_invalid_hex(self, qtbot, monkeypatch):
        seen: list[QColor] = []
        monkeypatch.setattr(
            QColorDialog,
            "getColor",
            staticmethod(lambda initial, *a, **kw: (seen.append(initial), QColor())[1]),
        )
        bar = SelectionPropertiesBar()
        qtbot.addWidget(bar)
        bar._current_color = "not-a-color"
        bar._pick_color()
        assert len(seen) == 1 and seen[0].isValid() and seen[0].name() == "#000000"

    def test_sync_from_legacy_windows_font_resolves_linux_family(self, qtbot):
        from app.core.fonts import available_ui_fonts, resolve_pdf_font_name

        bar = SelectionPropertiesBar()
        qtbot.addWidget(bar)
        bar.show()
        stamp = StampItem(
            page_idx=0,
            kind="watermark",
            rect=(0, 0, 100, 50),
            text="DRAFT",
            font_family="Times New Roman",
            font_size=40.0,
        )
        bar.sync_from_item(stamp)
        expected = resolve_pdf_font_name("Times New Roman")[0]
        assert expected in available_ui_fonts()
        assert bar.font_combo.currentText() == expected

    def test_rotate_90_cw_wraps_angle(self, qtbot):
        bar = SelectionPropertiesBar()
        qtbot.addWidget(bar)
        bar.angle_spin.setValue(90)
        bar._rotate_90_cw()
        assert bar.angle_spin.value() == 180
        bar.angle_spin.setValue(-90)
        bar._rotate_90_cw()
        assert bar.angle_spin.value() == 0

    def test_sync_from_mixed_items_without_emitting(self, qtbot):
        bar = SelectionPropertiesBar()
        qtbot.addWidget(bar)
        bar.show()
        emitted: list[tuple] = []
        bar.propertyChanged.connect(lambda k, v: emitted.append((k, v)))

        stamp = StampItem(page_idx=0, kind="watermark", rect=(0, 0, 100, 50), text="DRAFT", color_hex="#059669",
                          font_size=40.0, opacity=0.35, rotation=-45.0)
        bar.sync_from_item(stamp)
        assert emitted == []
        assert bar.isVisible()
        assert bar.lbl_badge.text() == "Selected: Watermark"
        assert bar.opacity_spin.value() == 35 and bar.angle_spin.value() == -45
        assert bar.font_wrap.isVisible() and bar.size_wrap.isVisible() and bar.color_wrap.isVisible()
        assert bar.order_wrap.isVisible() and bar.btn_lock.isVisible() and bar.btn_props.isVisible()
        bar.opacity_spin.setValue(55)
        assert emitted[-1] == ("opacity", 0.55)
        bar.btn_lock.click()
        assert emitted[-1] == ("locked", True)

        image = StampItem(page_idx=0, kind="image", rect=(0, 0, 100, 50))
        bar.sync_from_item(image)
        assert bar.lbl_badge.text() == "Selected: Image / Signature"
        assert not bar.btn_text.isVisible() and bar.order_wrap.isVisible()

        shape = ShapeItem(page_idx=0, shape_type="ellipse", rect=(0, 0, 10, 10), stroke_width=5.0, color_hex="#ef4444")
        bar.sync_from_item(shape)
        assert bar.lbl_badge.text() == "Selected: Circle"
        assert bar.stroke_spin.value() == 5 and bar.color_wrap.isVisible()
        assert not bar.size_wrap.isVisible() and not bar.btn_lock.isVisible()

        ink = InkStroke(page_idx=0, points=[(0, 0), (5, 5)], color_hex="#eab308", stroke_width=8.0, opacity=0.6,
                        is_highlighter=True)
        bar.sync_from_item(ink)
        assert bar.lbl_badge.text() == "Selected: Highlighter"
        assert bar.stroke_spin.value() == 8 and bar.opacity_spin.value() == 60

        mk = TextMarkup(page_idx=0, markup_type="highlight", rects=[(0, 0, 10, 10)], color_hex="#facc15", opacity=0.4)
        bar.sync_from_item(mk)
        assert bar.lbl_badge.text() == "Selected: Highlight"
        assert bar.opacity_wrap.isVisible() and not bar.size_wrap.isVisible()

        note = StickyNote(page_idx=0, x=1, y=1, text="Hi", color_hex="#facc15")
        bar.sync_from_item(note)
        assert bar.lbl_badge.text() == "Selected: Sticky Note"
        assert bar.btn_text.isVisible() and bar.btn_props.isVisible()
        assert not bar.opacity_wrap.isVisible()

        locked_out = WhiteoutBox(page_idx=0, rect=(0, 0, 10, 10), locked=True)
        bar.sync_from_item(locked_out)
        assert bar.lbl_badge.text() == "Selected: Whiteout"
        assert not bar.btn_delete.isEnabled() and not bar.order_wrap.isEnabled()
        assert bar.btn_lock.isChecked()

        bar.sync_from_item(RedactionBox(page_idx=0, rect=(0, 0, 10, 10)))
        assert bar.lbl_badge.text() == "Selected: Redaction"

        bar.sync_from_item(FloatingTextBox(page_idx=0, rect=(0, 0, 10, 10), html="<p>x</p>", plain_text="x"))
        assert bar.lbl_badge.text() == "Selected: Text Box"

        bar.sync_from_item(object())
        assert not bar.isVisible()
        bar.sync_from_item(None)
        assert not bar.isVisible()


class TestLeftToolsRail:
    def test_rail_items_buttons_and_initial_mode(self, qtbot):
        rail = LeftToolsRail()
        qtbot.addWidget(rail)
        assert list(rail.buttons) == ["view", "edit", "annotate", "organize", "forms", "protect", "export"]
        assert rail.buttons["view"][0].isChecked()
        assert not rail.btn_pan.isChecked()
        assert not rail.btn_copy.isEnabled()
        assert rail.width() >= 50

    def test_mode_selected_and_pan_exclusivity(self, qtbot):
        rail = LeftToolsRail()
        qtbot.addWidget(rail)
        events: list[tuple] = []
        rail.modeSelected.connect(lambda m: events.append(("mode", m)))
        rail.toolAction.connect(lambda a, d: events.append(("tool", a, d)))
        rail.buttons["annotate"][0].click()
        assert events[-1] == ("mode", "annotate")

        rail.btn_pan.click()
        assert rail.btn_pan.isChecked()
        assert events[-1] == ("tool", "tool:pan", {})

        rail.set_pan_active(True)
        assert not any(btn.isChecked() for btn, _ in rail.buttons.values())
        rail.set_pan_active(False, active_mode="annotate")
        assert not rail.btn_pan.isChecked()
        assert rail.buttons["annotate"][0].isChecked()
        rail.set_pan_active(True)
        assert rail.btn_pan.isChecked()
        rail.set_active_mode("export")
        assert rail.buttons["export"][0].isChecked()
        assert not rail.btn_pan.isChecked()

        rail.btn_copy.setEnabled(True)
        rail.btn_copy.click()
        assert events[-1] == ("tool", "copy_selection", {})

    def test_refresh_icon_theme_updates_icons(self, qtbot):
        rail = LeftToolsRail()
        qtbot.addWidget(rail)
        rail.refresh_icon_theme(True)
        assert rail._icon_color == "#e2e8f0"
        assert not rail.buttons["edit"][0].icon().isNull()
        rail.refresh_icon_theme(False)
        assert rail._icon_color == "#334155"
