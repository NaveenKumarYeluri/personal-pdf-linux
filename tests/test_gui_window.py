"""Headless Qt6 tests for MainWindow, DocumentTab, PDFPageWidget and app.main entry point.

All PDF fixtures are generated programmatically with fictional Indian names.
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QShortcut
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox

from app import APP_NAME, __version__
from app.core.models import InkStroke, ShapeItem, StampItem, StickyNote
from app.core.pdf_engine import PDFDocumentEngine, create_blank_pdf_bytes, create_sample_pdf_bytes
from app.ui.main_window import DocumentTab, MainWindow
from app.ui.page_widget import PDFPageWidget, _qcolor


@pytest.fixture(scope="module", autouse=True)
def _qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


@pytest.fixture(autouse=True)
def _isolate_settings(monkeypatch, tmp_path):
    """Use a throwaway XDG config dir and reset SignatureDialog state for every test."""
    cfg = tmp_path / "xdg-config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(cfg))
    from PySide6.QtCore import QSettings

    from app.ui.dialogs import SignatureDialog

    SignatureDialog._SAVED_SIGNATURES.clear()
    # Point Qt's INI store at the temporary directory so no user config is touched.
    QSettings.setPath(QSettings.NativeFormat, QSettings.UserScope, str(cfg))
    yield cfg
    SignatureDialog._SAVED_SIGNATURES.clear()


def _window(qtbot) -> MainWindow:
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    return win


def _sample_tab(qtbot) -> tuple[MainWindow, DocumentTab]:
    win = _window(qtbot)
    tab = win.load_sample_pdf()
    assert tab is not None
    return win, tab


class TestMainWindowBasics:
    def test_initial_branding_and_welcome_screen(self, qtbot):
        win = _window(qtbot)
        assert win.windowTitle() == APP_NAME
        assert APP_NAME == "Personal PDF Suite — Linux Edition"
        assert not win.windowIcon().isNull()
        assert win.tabs.count() == 0
        assert win.doc_stack.isHidden()
        assert not win.welcome_widget.isHidden()
        from PySide6.QtWidgets import QLabel

        label_texts = [lbl.text() for lbl in win.welcome_widget.findChildren(QLabel)]
        assert APP_NAME in label_texts
        assert not any("Windows Edition" in t for t in label_texts)
        assert win.tool_state["font_family"] == "Liberation Sans"
        assert win.dark_theme is False
        assert win.accent_color == "#ea2e3f"
        assert win.sidebar.isHidden()
        assert not win.ribbon.btn_save.isEnabled()

    def test_load_sample_pdf_populates_tabs_sidebar_and_title(self, qtbot):
        win, tab = _sample_tab(qtbot)
        assert tab.engine.page_count == 2
        assert win.tabs.count() == 1
        assert win.tabs.tabText(0) == "Sample_Document.pdf"
        assert win.windowTitle() == "Sample_Document.pdf — Personal PDF Suite"
        assert win.doc_stack.isVisible() and win.welcome_widget.isHidden()
        assert len(tab.page_widgets) == 2
        assert win.ribbon.page_input.text() == "1"
        assert win.ribbon.lbl_page_total.text() == "/ 2"
        assert win.sidebar.tabs.count() == 3
        assert win.status_bar.currentMessage().startswith("Opened Sample_Document.pdf (2 pages)")
        assert win.ribbon.btn_save.isEnabled()

    def test_open_pdf_bytes_blank_name_falls_back_to_document_pdf(self, qtbot):
        win = _window(qtbot)
        tab = win.open_pdf_bytes(create_blank_pdf_bytes(), "   ")
        assert tab is not None
        assert tab.engine.name == "document.pdf"
        assert win.tabs.tabText(0) == "document.pdf"
        assert win.windowTitle() == "document.pdf — Personal PDF Suite"

    def test_new_blank_and_open_status_pluralization(self, qtbot):
        win = _window(qtbot)
        blank = win.new_blank_pdf()
        assert blank is not None and blank.engine.page_count == 1
        assert "1 page)" in win.status_bar.currentMessage()
        sample = win.load_sample_pdf()
        assert sample is not None
        assert "2 pages)" in win.status_bar.currentMessage()

    def test_open_pdf_path_deduplicates_and_missing_file_removes_recent(self, qtbot, tmp_path, monkeypatch):
        win = _window(qtbot)
        pdf = tmp_path / "Project Kaveri.pdf"
        pdf.write_bytes(create_sample_pdf_bytes())
        tab1 = win.open_pdf_path(str(pdf))
        assert tab1 is not None
        assert win.tabs.count() == 1
        tab2 = win.open_pdf_path(str(pdf))
        assert tab2 is tab1
        assert win.tabs.count() == 1
        assert "Switched to open document" in win.status_bar.currentMessage()

        calls: list[str] = []
        monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a, **kw: calls.append(a[1])))
        missing = tmp_path / "Missing.pdf"
        win._record_recent_file(str(pdf))
        assert win.open_pdf_path(str(missing)) is None
        assert calls == ["Open PDF"]
        assert str(missing) not in win._load_recent_files()

    def test_open_pdf_bytes_authenticates_encrypted_document(self, qtbot, monkeypatch):
        from PySide6.QtWidgets import QInputDialog

        from app.core.document_ops import encrypt_pdf_aes256

        encrypted = encrypt_pdf_aes256(create_sample_pdf_bytes(), "kaveri")
        win = _window(qtbot)
        responses = iter([("wrong", True), ("kaveri", True)])
        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **kw: next(responses)))
        warnings: list[str] = []
        monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *a, **kw: warnings.append(a[1])))
        tab = win.open_pdf_bytes(encrypted, "Locked.pdf")
        assert tab is not None and tab.engine.page_count == 2
        assert warnings == ["Incorrect Password"]

        # Cancelled password prompt returns None without opening a tab
        monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **kw: ("", False)))
        assert win.open_pdf_bytes(encrypted, "Locked2.pdf") is None
        assert win.tabs.count() == 1

    def test_recent_files_persist_clear_and_deduplicate(self, qtbot, tmp_path):
        win = _window(qtbot)
        a = tmp_path / "Aarav Notes.pdf"
        b = tmp_path / "Priya Plan.pdf"
        a.write_bytes(create_blank_pdf_bytes())
        b.write_bytes(create_blank_pdf_bytes())
        win._record_recent_file(str(a))
        win._record_recent_file(str(b))
        win._record_recent_file(str(a))
        recent = win._load_recent_files()
        assert recent[0] == str(a.resolve())
        assert recent[1] == str(b.resolve())
        assert len(recent) == 2
        assert win._welcome_recent_label.text() == "Recent Files (2)"
        assert not win._welcome_recent_group.isHidden()

        # Duplicate entries written by older versions collapse on load
        from PySide6.QtCore import QSettings

        QSettings("Personal", "Personal PDF Suite").setValue(
            "recentFiles", [str(a.resolve()), str(a.resolve()), str(b.resolve())]
        )
        assert win._load_recent_files() == [str(a.resolve()), str(b.resolve())]

        win._remove_recent_file(str(a.resolve()))
        assert win._load_recent_files() == [str(b.resolve())]
        win._clear_recent_files()
        assert win._load_recent_files() == []
        assert win._welcome_recent_label.text() == "Recent Files"
        assert win._welcome_recent_group.isHidden()
        assert win.ribbon.recent_menu.actions()[0].text() == "No recent files"

    def test_theme_and_accent_persist_across_restarts(self, qtbot, _isolate_settings):
        win1 = _window(qtbot)
        assert win1.dark_theme is False
        assert win1.ribbon._accent_actions["#ea2e3f"].isChecked()
        win1.toggle_theme()
        win1.set_accent_theme("#2563eb", "#1d4ed8")
        assert win1.dark_theme is True
        assert win1.accent_color == "#2563eb"
        win1.close()

        win2 = MainWindow()
        qtbot.addWidget(win2)
        assert win2.dark_theme is True
        assert win2.accent_color == "#2563eb"
        assert win2.accent_hover == "#1d4ed8"
        assert win2.ribbon.act_theme.isChecked()
        assert win2.ribbon._accent_actions["#2563eb"].isChecked()
        win2.close()

        # INI string booleans ("false") parse accurately
        from PySide6.QtCore import QSettings

        QSettings("Personal", "Personal PDF Suite").setValue("darkTheme", "false")
        win3 = MainWindow()
        qtbot.addWidget(win3)
        assert win3.dark_theme is False
        assert not win3.ribbon.act_theme.isChecked()
        win3.close()

    def test_settings_stored_under_xdg_config(self, qtbot, _isolate_settings):
        win = _window(qtbot)
        win.toggle_theme()
        win.close()
        conf = _isolate_settings / "Personal" / "Personal PDF Suite.conf"
        assert conf.is_file()
        assert "darkTheme=true" in conf.read_text(encoding="utf-8")

    def test_sidebar_toggle_and_right_rail_sync(self, qtbot):
        win, tab = _sample_tab(qtbot)
        assert win.sidebar.isHidden()
        win._toggle_sidebar_tab(0)
        assert win.sidebar.isVisible()
        assert win._right_rail_tab_buttons[0][0].isChecked()
        win._toggle_sidebar_tab(1)
        assert win.sidebar.isVisible()
        assert win.sidebar.tabs.currentIndex() == 1
        assert win._right_rail_tab_buttons[1][0].isChecked()
        assert not win._right_rail_tab_buttons[0][0].isChecked()
        win._toggle_sidebar_tab(1)
        assert win.sidebar.isHidden()
        assert not win._right_rail_tab_buttons[1][0].isChecked()

    def test_shortcuts_are_registered(self, qtbot):
        win = _window(qtbot)
        seqs = {sc.key().toString() for sc in win.findChildren(QShortcut)}
        for expected in ("Ctrl+N", "Ctrl+O", "Ctrl+S", "Ctrl+Shift+S", "Ctrl+P", "Ctrl+W", "Ctrl+Shift+T", "Ctrl+F", "Ctrl+H", "Ctrl+Z", "Ctrl+Y", "Ctrl+0", "Ctrl+1", "Ctrl+2", "Ctrl+R", "Ctrl+B"):
            assert expected in seqs, expected


class TestDocumentTabs:
    def test_save_as_updates_tab_tooltip_and_recent_files(self, qtbot, tmp_path, monkeypatch):
        win = _window(qtbot)
        tab = win.new_blank_pdf()
        assert tab is not None and not tab.dirty
        win.ribbon.set_mode("edit")
        win._set_active_tool("add_text")
        pw0 = tab.page_widgets[0]
        QTest.mouseClick(pw0, Qt.LeftButton, Qt.NoModifier, QPoint(int(80 * pw0.zoom), int(80 * pw0.zoom)))
        assert pw0.active_editor is not None
        pw0.active_editor.selectAll()
        QTest.keyClicks(pw0.active_editor, "Project Kaveri note")
        win.floating_bar.btn_done.click()
        QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        assert tab.dirty is True
        assert win.tabs.tabText(0) == "* Untitled.pdf"
        assert "Unsaved changes" in win.tabs.tabToolTip(0)

        out_pdf = tmp_path / "blank_saved.pdf"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **kw: (str(out_pdf), "PDF Files (*.pdf)")))
        assert win.save_as_current_pdf() is True
        assert out_pdf.is_file()
        assert tab.dirty is False
        assert win.tabs.tabText(0) == "blank_saved.pdf"
        assert win.tabs.tabToolTip(0) == f"{out_pdf} (1 page)"
        assert win.windowTitle() == "blank_saved.pdf — Personal PDF Suite"
        assert str(out_pdf.resolve()) in [a.text() for a in win.ribbon.recent_menu.actions()]

        # Saving again writes in place without prompting for a path
        assert win.save_current_pdf() is True
        assert "Saved " in win.status_bar.currentMessage()

    def test_undo_redo_tracks_dirty_state_and_actions(self, qtbot):
        win, tab = _sample_tab(qtbot)
        assert not win.ribbon.btn_undo.isEnabled() and not win.ribbon.btn_redo.isEnabled()
        win.set_mode("edit")
        win._set_active_tool("add_text")
        pw0 = tab.page_widgets[0]
        QTest.mouseClick(pw0, Qt.LeftButton, Qt.NoModifier, QPoint(int(100 * pw0.zoom), int(200 * pw0.zoom)))
        pw0.active_editor.selectAll()
        QTest.keyClicks(pw0.active_editor, "Rohan Verma reviewed")
        win.floating_bar.btn_done.click()
        QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        assert tab.dirty is True
        assert win.ribbon.btn_undo.isEnabled() and not win.ribbon.btn_redo.isEnabled()
        assert win.tabs.tabText(0).startswith("* ")

        win.undo()
        assert tab.dirty is False
        assert win.ribbon.btn_redo.isEnabled()
        assert win.tabs.tabText(0) == "Sample_Document.pdf"
        win.redo()
        assert tab.dirty is True
        assert win.tabs.tabText(0).startswith("* ")

    def test_close_tab_reopen_and_batch_close_guards(self, qtbot, tmp_path, monkeypatch):
        win = _window(qtbot)
        paths = []
        for name in ("Aarav.pdf", "Priya.pdf", "Kabir.pdf"):
            path = tmp_path / name
            path.write_bytes(create_blank_pdf_bytes())
            paths.append(path)
            win.open_pdf_path(str(path))
        assert win.tabs.count() == 3

        # Invalid indices are ignored safely
        win._close_tabs_to_left(0)
        win._close_tabs_to_right(2)
        win._close_tabs_to_left(-1)
        win._close_tabs_to_right(99)
        assert win.tabs.count() == 3

        win._close_tabs_to_left(2)
        assert win.tabs.count() == 1
        assert "Closed 2 tabs to the left" in win.status_bar.currentMessage()

        win._reopen_last_closed_tab()
        assert win.tabs.count() == 2
        win._reopen_last_closed_tab()
        assert win.tabs.count() == 3

        win._close_other_tabs(0)
        assert win.tabs.count() == 1
        assert "Closed 2 other tabs" in win.status_bar.currentMessage()

    def test_reopen_last_closed_tab_restores_closed_pdf(self, qtbot, tmp_path):
        win = _window(qtbot)
        path = tmp_path / "Meera Notes.pdf"
        path.write_bytes(create_sample_pdf_bytes())
        tab = win.open_pdf_path(str(path))
        assert tab is not None
        win._close_tab(0)
        assert win.tabs.count() == 0
        assert win.doc_stack.isHidden() and win.welcome_widget.isVisible()
        assert win.windowTitle() == APP_NAME
        reopened = win._reopen_last_closed_tab()
        assert reopened is not None
        assert win.tabs.count() == 1
        assert reopened.engine.page_count == 2
        assert win._reopen_last_closed_tab() is None
        assert "No recently closed PDF to reopen" in win.status_bar.currentMessage()

    def test_middle_click_on_tab_closes_it(self, qtbot, tmp_path):
        win = _window(qtbot)
        for name in ("One.pdf", "Two.pdf"):
            path = tmp_path / name
            path.write_bytes(create_blank_pdf_bytes())
            win.open_pdf_path(str(path))
        assert win.tabs.count() == 2
        rect = win.tabs.tabRect(0)
        QTest.mouseClick(win.tabs, Qt.MiddleButton, Qt.NoModifier, rect.center())
        QApplication.processEvents()
        assert win.tabs.count() == 1

    def test_tab_context_menu_actions(self, qtbot, tmp_path, monkeypatch):
        win = _window(qtbot)
        path = tmp_path / "Sneha Draft.pdf"
        path.write_bytes(create_sample_pdf_bytes())
        tab = win.open_pdf_path(str(path))
        assert tab is not None

        class _FakeMenu(QMenu):
            pick = "Copy File Name"

            def exec(self, *a, **kw):
                for act in self.actions():
                    if act.text() == self.pick:
                        return act
                return None

        monkeypatch.setattr("app.ui.main_window.QMenu", _FakeMenu)
        pos = win.tabs.tabRect(0).center()
        win._on_tab_context_menu(pos)
        assert QApplication.clipboard().text() == "Sneha Draft.pdf"

        _FakeMenu.pick = "Copy File Path"
        win._on_tab_context_menu(pos)
        assert QApplication.clipboard().text() == str(path)

        _FakeMenu.pick = "Open Containing Folder"
        opened: list[object] = []
        monkeypatch.setattr("app.ui.main_window.QDesktopServices.openUrl", staticmethod(lambda url: (opened.append(url), True)[1]))
        win._on_tab_context_menu(pos)
        assert opened and "Opened folder:" in win.status_bar.currentMessage()

        _FakeMenu.pick = "Open Containing Folder"
        monkeypatch.setattr("app.ui.main_window.QDesktopServices.openUrl", staticmethod(lambda url: False))
        win._on_tab_context_menu(pos)
        assert "Could not open folder:" in win.status_bar.currentMessage()

        _FakeMenu.pick = "Reload from Disk"
        path.write_bytes(create_blank_pdf_bytes())
        win._on_tab_context_menu(pos)
        assert tab.engine.page_count == 1
        assert "Reloaded Sneha Draft.pdf from disk" in win.status_bar.currentMessage()

    def test_reload_tab_from_disk_clamps_page_and_prompts_when_dirty(self, qtbot, tmp_path, monkeypatch):
        win = _window(qtbot)
        path = tmp_path / "Vikram.pdf"
        path.write_bytes(create_sample_pdf_bytes())
        tab = win.open_pdf_path(str(path))
        assert tab is not None
        win.go_to_page(1)
        assert tab.current_page == 1
        path.write_bytes(create_blank_pdf_bytes())
        assert win._reload_tab_from_disk(tab) is True
        assert tab.engine.page_count == 1
        assert tab.current_page == 0

        # Dirty document asks for confirmation; Cancel aborts the reload
        tab.dirty = True
        monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **kw: QMessageBox.Cancel))
        assert win._reload_tab_from_disk(tab) is False
        monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **kw: QMessageBox.Yes))
        assert win._reload_tab_from_disk(tab) is True
        assert tab.dirty is False

    def test_confirm_save_tab_respects_choice(self, qtbot, monkeypatch):
        win = _window(qtbot)
        tab = win.new_blank_pdf()
        assert tab is not None and not tab.dirty
        assert win._confirm_save_tab(tab) is True

        tab.dirty = True
        monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **kw: QMessageBox.Cancel))
        assert win._confirm_save_tab(tab) is False
        monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **kw: QMessageBox.Discard))
        assert win._confirm_save_tab(tab) is True
        monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *a, **kw: QMessageBox.Save))
        monkeypatch.setattr(win, "save_current_pdf", lambda: True)
        assert win._confirm_save_tab(tab) is True

    def test_ampersand_in_filename_is_escaped(self, qtbot, tmp_path):
        win = _window(qtbot)
        path = tmp_path / "Notes & Plans.pdf"
        path.write_bytes(create_blank_pdf_bytes())
        tab = win.open_pdf_path(str(path))
        assert tab is not None
        assert win.tabs.tabText(0) == "Notes && Plans.pdf"
        assert win._escape_mnemonic("A & B") == "A && B"
        win._record_recent_file(str(path))
        texts = [a.text() for a in win.ribbon.recent_menu.actions()]
        assert str(path).replace("&", "&&") in texts

    def test_replace_tab_document_preserves_rich_tab_tooltip(self, qtbot):
        win, tab = _sample_tab(qtbot)
        tooltip_before = win.tabs.tabToolTip(0)
        assert "2 pages" in tooltip_before
        win._replace_tab_document(tab, create_blank_pdf_bytes(), mark_dirty=False, record_undo=False)
        assert tab.engine.page_count == 1
        assert "1 page" in win.tabs.tabToolTip(0)
        assert win.tabs.tabToolTip(0) != tooltip_before


class TestMainWindowToolsAndSearch:
    def test_modes_and_tool_actions(self, qtbot):
        win, tab = _sample_tab(qtbot)
        win.set_mode("edit")
        assert win.ribbon.current_mode == "edit"
        assert win.left_rail.buttons["edit"][0].isChecked()
        win._on_tool_action("tool:pan", {})
        assert win.tool_state["tool"] == "pan"
        assert win.left_rail.btn_pan.isChecked()
        win._on_tool_action("tool:pan_off", {})
        assert win.tool_state["tool"] == "edit_text"
        win.set_mode("annotate")
        win._set_active_tool("highlighter")
        assert win.tool_state["color"] == win._hl_color
        win._set_active_tool("pen")
        assert win.tool_state["color"] == win._ink_color

    def test_place_stamp_selects_and_syncs_selection_bar(self, qtbot):
        win, tab = _sample_tab(qtbot)
        win.set_mode("annotate")
        win._on_tool_action("place_stamp", {"label": "APPROVED"})
        stamps = tab.engine.stamps[0]
        assert len(stamps) == 1
        assert stamps[0].text == "APPROVED"
        assert stamps[0].font_family == "Liberation Sans"
        pw0 = tab.page_widgets[0]
        assert pw0.selected_item is stamps[0]
        assert win.ribbon.selection_bar.isVisible()
        assert win.ribbon.selection_bar.lbl_badge.text() == "Selected: Stamp"
        assert tab.dirty is True
        assert len(tab.undo_stack) == 1

        win.undo()
        assert tab.engine.stamps.get(0, []) == []
        win.redo()
        assert len(tab.engine.stamps[0]) == 1

    def test_draw_color_action_updates_tool_and_selected_item(self, qtbot, monkeypatch):
        from PySide6.QtWidgets import QColorDialog

        win, tab = _sample_tab(qtbot)
        win.set_mode("annotate")
        win._on_tool_action("place_stamp", {"label": "REVIEWED"})
        stp = tab.engine.stamps[0][0]
        monkeypatch.setattr(QColorDialog, "getColor", staticmethod(lambda *a, **kw: QColor("#2563eb")))
        win._on_tool_action("pick_color", {})
        assert stp.color_hex == "#2563eb"
        assert "Updated selected item color" in win.status_bar.currentMessage()

        win._clear_selected_items(tab)
        win._on_tool_action("pick_color", {})
        assert win._ink_color == "#2563eb"
        assert win.tool_state["color"] == "#2563eb"

    def test_place_image_overlay_normalizes_non_png_bytes(self, qtbot):
        from PIL import Image
        import io

        buf = io.BytesIO()
        Image.new("RGB", (40, 20), (200, 30, 30)).save(buf, format="BMP")
        win, tab = _sample_tab(qtbot)
        assert win._place_image_overlay(tab, buf.getvalue(), max_w=100.0, max_h=100.0) is True
        stp = tab.engine.stamps[0][-1]
        assert stp.kind == "image"
        assert stp.image_bytes.startswith(b"\x89PNG\r\n\x1a\n")
        assert stp.rect[2] - stp.rect[0] > stp.rect[3] - stp.rect[1]
        # Corrupt image data is rejected with a warning
        warnings: list[str] = []
        orig = QMessageBox.warning
        try:
            QMessageBox.warning = staticmethod(lambda *a, **kw: warnings.append(a[1]))
            assert win._place_image_overlay(tab, b"not-an-image", max_w=50.0, max_h=50.0) is False
        finally:
            QMessageBox.warning = orig
        assert warnings == ["Insert Image"]

    def test_search_hits_navigation_and_tooltip(self, qtbot):
        win, tab = _sample_tab(qtbot)
        win.run_search("Kaveri")
        assert len(tab.search_hits) >= 1
        assert win.ribbon.lbl_search_count.text() == f"1/{len(tab.search_hits)}"
        assert "Kaveri" in win.ribbon.lbl_search_count.toolTip()
        win.step_search(1)
        assert win.ribbon.lbl_search_count.text().startswith("1/") or tab.search_idx == 0
        win.run_search("ZZZ_NoSuchText_ZZZ")
        assert win.ribbon.lbl_search_count.text() == "0/0"
        assert "No matches" in win.ribbon.lbl_search_count.toolTip()
        win._clear_search()
        assert tab.search_hits == []
        assert win.ribbon.lbl_search_count.toolTip() == ""

    def test_zoom_modes_rotation_and_page_navigation(self, qtbot):
        win, tab = _sample_tab(qtbot)
        win.set_zoom_mode("100%")
        assert abs(tab.zoom - 1.0) < 0.01
        assert win.ribbon.btn_zoom_mode.text() == "100%"
        win.set_zoom_mode("150%")
        assert abs(tab.zoom - 1.5) < 0.01
        win.step_zoom(1.15)
        assert abs(tab.zoom - 1.725) < 0.01
        win.step_zoom(0.85)
        assert abs(tab.zoom - 1.46625) < 0.01
        # Invalid zoom factors and labels are ignored/clamped
        win.step_zoom(float("nan"))
        win.step_zoom(0)
        win.set_zoom_mode("not-a-zoom")
        assert win.ribbon.btn_zoom_mode.text() == "147%"
        win.set_zoom_mode("1000%")
        assert abs(tab.zoom - 4.0) < 1e-6
        assert win.ribbon.btn_zoom_mode.text() == "400%"
        win.set_zoom_mode("10%")
        assert abs(tab.zoom - 0.25) < 1e-6
        assert win.ribbon.btn_zoom_mode.text() == "25%"
        win.set_zoom_mode("Fit Width")
        assert win.ribbon.btn_zoom_mode.text() == "Fit Width"

        win.rotate_clockwise()
        assert tab.rotation == 90
        win._rotate_view(-90)
        assert tab.rotation == 0
        win._rotate_view(450)
        assert tab.rotation == 90
        win._rotate_view(-450)
        assert tab.rotation == 0

        win.go_to_page(1)
        assert tab.current_page == 1
        win.jump_page_delta(1)
        assert tab.current_page == 1
        win.jump_page_delta(-1)
        assert tab.current_page == 0
        win._navigate_page("last")
        assert tab.current_page == 1
        win._navigate_page("first")
        assert tab.current_page == 0
        win._navigate_page("next")
        assert tab.current_page == 1
        win._navigate_page("prev")
        assert tab.current_page == 0

    def test_link_clicked_reports_failures_and_ignores_non_finite_targets(self, qtbot, monkeypatch):
        win, tab = _sample_tab(qtbot)
        status: list[str] = []
        monkeypatch.setattr("app.ui.main_window.QDesktopServices.openUrl", staticmethod(lambda url: False))
        win._on_link_clicked(tab, {"uri": "https://example.com/kaveri"})
        assert "Could not open link: https://example.com/kaveri" in win.status_bar.currentMessage()
        monkeypatch.setattr("app.ui.main_window.QDesktopServices.openUrl", staticmethod(lambda url: True))
        win._on_link_clicked(tab, {"uri": "www.example.com"})
        assert "Opened link: https://www.example.com" in win.status_bar.currentMessage()
        win._on_link_clicked(tab, {"uri": "javascript:alert(1)"})
        assert status == []

        # Non-finite link coordinates fall back to (0, 0) safely
        win._on_link_clicked(tab, {"page": 1, "to": (float("nan"), float("inf"))})
        assert "Jumped to Page 2" in win.status_bar.currentMessage()
        import pymupdf

        win._on_link_clicked(tab, {"kind": pymupdf.LINK_NAMED, "name": "LastPage"})
        assert tab.current_page == 1
        win._on_link_clicked(tab, {"kind": pymupdf.LINK_NAMED, "name": "FirstPage"})
        assert tab.current_page == 0
        win._on_link_clicked(tab, {"kind": pymupdf.LINK_GOTO, "page": 99})
        assert tab.current_page == 0

    def test_metadata_dialog_no_false_dirty_for_none_fields(self, qtbot, monkeypatch):
        from app.ui.dialogs import MetadataDialog

        win = _window(qtbot)
        tab = win.new_blank_pdf()
        captured: list[dict] = []

        class _FakeMeta:
            @staticmethod
            def get_metadata(pdf_bytes):
                return {"title": None, "author": None, "subject": None, "keywords": None, "pageCount": 1}

            @staticmethod
            def update_metadata(pdf_bytes, meta):
                captured.append(dict(meta))
                return pdf_bytes

        monkeypatch.setattr("app.ui.main_window.get_metadata", _FakeMeta.get_metadata)
        monkeypatch.setattr("app.ui.main_window.update_metadata", _FakeMeta.update_metadata)
        monkeypatch.setattr(MetadataDialog, "exec", lambda self: MetadataDialog.Accepted)
        win.open_metadata_dialog()
        assert tab.dirty is False
        assert tab.undo_stack == []
        assert captured == []
        assert win.status_bar.currentMessage() == "No changes to document properties"

    def test_document_stem_uses_safe_cleaner(self, qtbot):
        win = _window(qtbot)
        assert win._document_stem("Sample_Document.pdf") == "Sample_Document"
        assert win._document_stem("   ") == "document"
        assert win._document_stem(".pdf") == "document"
        assert win._document_stem(None) == "document"

    def test_export_actions_append_default_extensions(self, qtbot, tmp_path, monkeypatch):
        win, tab = _sample_tab(qtbot)
        target = tmp_path / "export_no_ext"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **kw: (str(target), "PNG Image (*.png)")))
        win._on_tool_action("export_png", {})
        assert (tmp_path / "export_no_ext.png").is_file()

        txt_target = tmp_path / "export_text_no_ext"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **kw: (str(txt_target), "Text File (*.txt)")))
        win._on_tool_action("export_text", {})
        assert (tmp_path / "export_text_no_ext.txt").is_file()
        assert "Project Kaveri" in (tmp_path / "export_text_no_ext.txt").read_text(encoding="utf-8")


class TestPageWidget:
    def test_qcolor_falls_back_to_black_on_invalid_input(self):
        assert _qcolor("not-a-color").name() == "#000000"
        assert _qcolor("").name() == "#000000"
        c = _qcolor("#2563eb", 0.5)
        assert c.name() == "#2563eb" and abs(c.alphaF() - 0.5) < 0.01
        assert _qcolor("#2563eb", 5.0).alphaF() == 1.0
        assert _qcolor("#2563eb", -2.0).alphaF() == 0.0

    def test_initial_state_and_cursor_for_tools(self, qtbot):
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        pw = PDFPageWidget(eng, 0, zoom=1.0)
        qtbot.addWidget(pw)
        assert pw.active_tool == "select"
        assert pw.tool_font == "Liberation Sans"
        assert pw.active_editor is None
        assert pw.needs_render() is False
        assert pw.size().width() > 100 and pw.size().height() > 100
        pw.set_tool_state("pen", color="#059669", width=5.0, opacity=0.8)
        assert pw.tool_color == "#059669" and pw.tool_width == 5.0 and pw.tool_opacity == 0.8
        assert pw.cursor().shape() == Qt.CrossCursor
        pw.set_tool_state("eraser")
        assert pw.cursor().shape() == Qt.BitmapCursor
        pw.set_tool_state("pan")
        assert pw.cursor().shape() == Qt.OpenHandCursor
        eng.close()

    def test_select_all_text_and_clear_selection(self, qtbot):
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        pw = PDFPageWidget(eng, 0, zoom=1.0)
        qtbot.addWidget(pw)
        count = pw.select_all_text()
        assert count > 0
        selected = pw.get_selected_text()
        assert "Project Kaveri" in selected
        assert len(pw.get_selected_quads()) > 0
        pw.clear_text_selection()
        assert pw.get_selected_text() == ""
        assert pw.get_selected_quads() == []
        eng.close()

    def test_in_place_editor_open_commit_and_cancel(self, qtbot):
        win, tab = _sample_tab(qtbot)
        pw = tab.page_widgets[0]
        blk = next(b for b in tab.engine.extract_text_blocks(0) if "Project Kaveri" in b.plain_text)
        ed = pw.open_editor_for_block(blk)
        assert pw.active_editor is ed
        assert ed.toPlainText() == blk.plain_text
        ed.selectAll()
        QTest.keyClicks(ed, "Bharat Systems Lab review")
        pw.commit_active_editor()
        assert pw.active_editor is None
        op = tab.engine.in_place_edits[0][blk.block_id]
        assert "Bharat Systems Lab review" in op.new_html
        assert tab.dirty is True

        win2, tab2 = _sample_tab(qtbot)
        pw2 = tab2.page_widgets[0]
        blk2 = next(b for b in tab2.engine.extract_text_blocks(0) if "Project Kaveri" in b.plain_text)
        ed2 = pw2.open_editor_for_block(blk2)
        ed2.selectAll()
        QTest.keyClicks(ed2, "Discarded")
        pw2.cancel_active_editor()
        assert pw2.active_editor is None
        assert tab2.engine.in_place_edits == {}

    def test_drawing_shape_and_ink_updates_engine_and_signals(self, qtbot):
        win = _window(qtbot)
        tab = win.new_blank_pdf()
        pw = tab.page_widgets[0]
        added: list[tuple] = []
        pw.annotationAdded.connect(lambda p, k, item: added.append((p, k, item)))
        win.set_mode("annotate")
        win._set_active_tool("rect")
        QTest.mousePress(pw, Qt.LeftButton, Qt.NoModifier, QPoint(60, 60))
        QTest.mouseMove(pw, QPoint(180, 140))
        QTest.mouseRelease(pw, Qt.LeftButton, Qt.NoModifier, QPoint(180, 140))
        assert len(tab.engine.shapes[0]) == 1
        assert added[-1][:2] == (0, "shape")
        assert tab.dirty is True and len(tab.undo_stack) == 1

        win._set_active_tool("pen")
        QTest.mousePress(pw, Qt.LeftButton, Qt.NoModifier, QPoint(40, 200))
        QTest.mouseMove(pw, QPoint(90, 220))
        QTest.mouseMove(pw, QPoint(140, 210))
        QTest.mouseRelease(pw, Qt.LeftButton, Qt.NoModifier, QPoint(140, 210))
        assert len(tab.engine.ink_strokes[0]) == 1
        assert added[-1][:2] == (0, "ink")
        assert len(tab.undo_stack) == 2

    def test_hit_test_helpers_for_overlays(self, qtbot):
        eng = PDFDocumentEngine(create_blank_pdf_bytes(), "blank.pdf")
        pw = PDFPageWidget(eng, 0, zoom=1.0)
        qtbot.addWidget(pw)
        stp = StampItem(page_idx=0, kind="stamp", rect=(50.0, 60.0, 150.0, 100.0), text="OK")
        eng.stamps[0] = [stp]
        item, mode = pw._hit_overlay_item(100.0, 80.0)
        assert item is stp and mode == "move"
        assert pw._hit_overlay_item(10.0, 10.0) == (None, "")

        note = StickyNote(page_idx=0, x=200.0, y=200.0, text="Note")
        eng.sticky_notes[0] = [note]
        assert pw._find_sticky_note_at(200.0, 200.0) is note
        assert pw._find_sticky_note_at(0.0, 0.0) is None

        shape = ShapeItem(page_idx=0, shape_type="ellipse", rect=(300.0, 300.0, 360.0, 360.0))
        assert PDFPageWidget._hits_shape(shape, 360.0, 330.0, 2.0) is True
        assert PDFPageWidget._hits_shape(shape, 330.0, 330.0, 2.0) is False
        assert PDFPageWidget._hits_shape(shape, 0.0, 0.0, 2.0) is False

        ink = InkStroke(
            page_idx=0, points=[(10.0, 10.0), (30.0, 30.0)], color_hex="#000000", stroke_width=4.0
        )
        assert PDFPageWidget._hits_ink_stroke(ink, 20.0, 20.0, 4.0) is True
        assert PDFPageWidget._hits_ink_stroke(ink, 80.0, 80.0, 4.0) is False

        assert PDFPageWidget._annotation_bounds(stp) == (50.0, 60.0, 150.0, 100.0)
        assert PDFPageWidget._annotation_bounds(note) is not None
        assert PDFPageWidget._annotation_bounds(shape) == (300.0, 300.0, 360.0, 360.0)
        assert PDFPageWidget._annotation_bounds(ink) is not None
        assert PDFPageWidget._annotation_bounds(object()) is None
        eng.close()

    def test_context_menu_on_empty_canvas_and_overlay(self, qtbot):
        eng = PDFDocumentEngine(create_blank_pdf_bytes(), "blank.pdf")
        pw = PDFPageWidget(eng, 0, zoom=1.0)
        qtbot.addWidget(pw)
        menu = pw.build_context_menu(QPointF(10.0, 10.0))
        labels = [a.text() for a in menu.actions() if a.text()]
        assert "Add Sticky Note Here..." in labels
        assert "Add Text Here" in labels

        stp = StampItem(page_idx=0, kind="stamp", rect=(80.0, 120.0, 220.0, 170.0), text="DRAFT")
        eng.stamps[0] = [stp]
        menu2 = pw.build_context_menu(QPointF(150.0, 145.0))
        labels2 = [a.text() for a in menu2.actions() if a.text()]
        assert any("Rotate Overlay" in t for t in labels2)
        assert any("Delete" in t for t in labels2)
        eng.close()

    def test_compute_text_overlay_rect_scales_with_text(self, qtbot):
        r_short = PDFPageWidget.compute_text_overlay_rect("OK", "Liberation Sans", 18.0, 100.0, 100.0, kind="stamp")
        r_long = PDFPageWidget.compute_text_overlay_rect(
            "APPROVED BY BHARAT SYSTEMS LAB", "Liberation Sans", 18.0, 100.0, 100.0, kind="stamp"
        )
        assert r_long[2] - r_long[0] > r_short[2] - r_short[0]
        cx = (r_short[0] + r_short[2]) / 2.0
        cy = (r_short[1] + r_short[3]) / 2.0
        assert abs(cx - 100.0) < 1e-6 and abs(cy - 100.0) < 1e-6

    def test_zoom_rotation_and_deferred_render(self, qtbot):
        eng = PDFDocumentEngine(create_sample_pdf_bytes(), "sample.pdf")
        pw = PDFPageWidget(eng, 0, zoom=1.0, defer_render=True)
        qtbot.addWidget(pw)
        assert pw._pixmap is None
        w0, h0 = pw.width(), pw.height()
        pw.set_view_params(2.0, 90, render_now=False)
        assert pw.rotation == 90
        assert pw.width() > w0 and pw.height() > h0
        pw.refresh_render()
        assert pw._pixmap is not None
        assert pw.needs_render() is False
        eng.close()


class TestEntryPoint:
    def test_version_and_check_probes(self, capsys):
        from app.main import main

        assert main(["--version"]) == 0
        out = capsys.readouterr().out.strip()
        assert out == f"{APP_NAME} v{__version__}"
        assert main(["--check"]) == 0
        out = capsys.readouterr().out
        assert APP_NAME in out and "PySide6 ready" in out and "fonts=" in out

    def test_parser_accepts_optional_file(self):
        from app.main import _build_parser

        args = _build_parser().parse_args(["/tmp/Example.pdf"])
        assert args.file == "/tmp/Example.pdf"
        assert args.version is False and args.check is False

    def test_main_window_opens_initial_file(self, qtbot, tmp_path):
        pdf = tmp_path / "Ananya Sample.pdf"
        pdf.write_bytes(create_sample_pdf_bytes())
        win = MainWindow(initial_file=str(pdf))
        qtbot.addWidget(win)
        win.show()
        assert win.tabs.count() == 1
        assert win.tabs.tabText(0) == "Ananya Sample.pdf"
        assert win.tabs.tabToolTip(0).startswith(str(pdf))

    def test_main_launches_and_shows_main_window(self, monkeypatch, tmp_path, _isolate_settings):
        import app.main as entry

        created: list[MainWindow] = []
        orig_cls = entry.MainWindow if hasattr(entry, "MainWindow") else None
        from app.ui.main_window import MainWindow as RealMainWindow

        class _TrackingWindow(RealMainWindow):
            def __init__(self, initial_file=None):
                super().__init__(initial_file=initial_file)
                created.append(self)

        monkeypatch.setattr("app.ui.main_window.MainWindow", _TrackingWindow)
        monkeypatch.setattr(QApplication, "exec", lambda self: 0)
        pdf = tmp_path / "Kabir Sample.pdf"
        pdf.write_bytes(create_sample_pdf_bytes())
        assert entry.main([str(pdf)]) == 0
        assert len(created) == 1
        win = created[0]
        assert win.tabs.count() == 1
        assert win.tabs.tabText(0) == "Kabir Sample.pdf"
        assert QApplication.instance().desktopFileName() == "personal-pdf-suite"
        win.close()
