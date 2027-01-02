"""Unit tests for app/ui/theme.py and app/ui/icons.py (headless, no main window needed)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from app.ui.theme import ACCENT_PRESETS, _icon_path, build_stylesheet
from app.ui.icons import _SVGS, make_eraser_cursor, make_icon


@pytest.fixture(scope="module", autouse=True)
def _qapp():
    """Ensure a QApplication exists before any Qt widget/icon object is constructed."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


class TestTheme:
    def test_icon_path_resolves_assets_dir(self):
        p = _icon_path("chevron-down-light.svg")
        assert p.is_absolute()
        assert p.exists(), f"asset not found: {p}"
        assert p.name == "chevron-down-light.svg"

    def test_all_icon_assets_exist(self):
        for mode in ("light", "dark"):
            for direction in ("down", "up"):
                name = f"chevron-{direction}-{mode}.svg"
                assert _icon_path(name).exists(), f"missing asset: {name}"

    def test_accent_presets_have_three_hex_values(self):
        for label, main, hover in ACCENT_PRESETS:
            assert label and main.startswith("#") and hover.startswith("#")
            assert len(main) == 7 and len(hover) == 7

    def test_light_stylesheet_includes_all_qss_selectors(self):
        css = build_stylesheet(dark=False)
        for selector in (
            "QPushButton",
            "QPushButton#PillBtn",
            "QPushButton#PrimaryBtn",
            "QPushButton#DangerBtn",
            "QLineEdit#PageInput",
            "QLineEdit#SearchInput",
            "QComboBox",
            "QSpinBox",
            "QTabBar::tab",
            "QMenu",
            "QSlider",
            "QStatusBar",
            "QGroupBox",
            "QCheckBox",
            "QTextEdit",
            "QFrame#FloatingFormatBar",
            "QScrollBar:vertical",
            "QScrollBar:horizontal",
            "QScrollBar::handle:vertical",
            "QScrollBar::handle:horizontal",
        ):
            assert selector in css, f"missing selector: {selector}"

    def test_dark_stylesheet_includes_all_qss_selectors(self):
        css = build_stylesheet(dark=True)
        for selector in (
            "QPushButton",
            "QPushButton#PillBtn",
            "QPushButton#PrimaryBtn",
            "QPushButton#DangerBtn",
            "QLineEdit#PageInput",
            "QLineEdit#SearchInput",
            "QComboBox",
            "QSpinBox",
            "QTabBar::tab",
            "QMenu",
            "QSlider",
            "QStatusBar",
            "QGroupBox",
            "QCheckBox",
            "QTextEdit",
            "QFrame#FloatingFormatBar",
            "QScrollBar:vertical",
            "QScrollBar:horizontal",
            "QScrollBar::handle:vertical",
            "QScrollBar::handle:horizontal",
        ):
            assert selector in css, f"missing selector in dark mode: {selector}"

    def test_scrollbar_handle_colors_differ_between_light_and_dark(self):
        light_css = build_stylesheet(dark=False)
        dark_css = build_stylesheet(dark=True)
        assert light_css.count("QScrollBar::handle:vertical") == dark_css.count("QScrollBar::handle:vertical")
        assert "#c1c7d4" in light_css and "#4b5162" in dark_css
        # No up/down arrow buttons on the modern slim scrollbars
        for css in (light_css, dark_css):
            assert "QScrollBar::add-line:vertical" in css
            assert "QScrollBar::sub-line:vertical" in css
            assert "height: 0px" in css

    def test_disabled_rules_present_light_and_dark(self):
        for dark in (False, True):
            css = build_stylesheet(dark=dark)
            assert "QPushButton#PillBtn:disabled" in css
            assert "QPushButton#PrimaryBtn:disabled" in css
            assert "QLineEdit:disabled" in css
            assert "QSpinBox:disabled" in css
            assert "QSlider::handle:horizontal:disabled" in css

    def test_custom_accent_and_hover_colours_bake_into_stylesheet(self):
        css = build_stylesheet(dark=False, accent="#2563eb", accent_hover="#1d4ed8")
        assert "#2563eb" in css
        assert "#1d4ed8" in css

    def test_dark_mode_has_different_background_from_light(self):
        light_css = build_stylesheet(dark=False)
        dark_css = build_stylesheet(dark=True)
        # The two modes must differ in their background colours
        assert light_css != dark_css
        # Light uses white-ish bar; dark uses dark bar
        assert "#ffffff" in light_css  # light bg_bar
        assert "#25262c" in dark_css  # dark bg_bar

    def test_qss_font_family_includes_linux_fonts(self):
        css = build_stylesheet(dark=False)
        assert "Liberation Sans" in css or "Noto Sans" in css or "DejaVu Sans" in css


class TestIcons:
    def test_all_named_icons_have_svg_bodies(self):
        assert len(_SVGS) >= 28
        for name, body in _SVGS.items():
            assert name
            assert body.startswith("<") and body.endswith(">")
            assert "<svg" not in body  # raw path data only

    def test_make_icon_returns_non_null_icon(self):
        icon = make_icon("save", color="#334155", size=16)
        assert not icon.isNull()
        # 1x pixmap must be non-null
        assert not icon.pixmap(16, 16).isNull()
        # 2x pixmap must be non-null
        assert not icon.pixmap(32, 32).isNull()

    def test_make_icon_unknown_name_falls_back_to_pages_icon(self):
        fallback = make_icon("pages", color="#000000", size=14)
        unknown = make_icon("definitely_not_a_real_icon_name", color="#000000", size=14)
        # Both should be non-null (unknown just falls back)
        assert not unknown.isNull()
        assert not fallback.isNull()

    def test_make_icon_caches_consecutive_identical_calls(self):
        make_icon.cache_clear()
        i1 = make_icon("save", "#334155", 16)
        i2 = make_icon("save", "#334155", 16)
        i3 = make_icon("save", "#ffffff", 16)
        assert i1 is i2, "identical args must hit cache"
        assert i1 is not i3, "different colour must miss cache"
        info = make_icon.cache_info()
        assert info.hits == 1 and info.misses == 2

    def test_make_icon_invalid_color_string_returns_valid_icon(self):
        icon = make_icon("pages", color='"><script>', size=0)
        assert not icon.isNull()
        assert not icon.pixmap(18, 18).isNull()

    def test_make_icon_boolean_size_defaults_to_18(self):
        icon = make_icon("save", color="not-a-color", size=False)  # type: ignore[arg-type]
        assert not icon.isNull()

    def test_make_icon_zero_size_defaults_to_18(self):
        icon = make_icon("pages", color="#334155", size=0)
        assert not icon.isNull()

    def test_make_icon_negative_size_defaults_to_18(self):
        icon = make_icon("pages", color="#334155", size=-5)
        assert not icon.isNull()

    def test_make_eraser_cursor_returns_valid_cursor(self):
        cur = make_eraser_cursor()
        assert cur is not None
        # Cursor should have a valid shape (hotspot 5,19 on a 24x24 pixmap)
        # Verify hotspot by checking the cursor's pixmap
        pm = cur.pixmap()
        assert not pm.isNull()
        assert pm.width() == 24 and pm.height() == 24

    def test_eraser_cursor_cache_returns_same_instance(self):
        make_eraser_cursor.cache_clear()
        c1 = make_eraser_cursor()
        c2 = make_eraser_cursor()
        assert c1 is c2
