"""app/ui/ — Qt6 UI widgets (M3–M5: light/dark theme, icons, ribbon, sidebar, editor, dialogs).

Early development placeholder; module-level docstring and basic exports added
here to keep import resolved for `python -m compileall`.
"""

from app.ui.theme import ACCENT_PRESETS, build_stylesheet
from app.ui.icons import make_icon, make_eraser_cursor

__all__ = [
    "ACCENT_PRESETS",
    "build_stylesheet",
    "make_icon",
    "make_eraser_cursor",
]
