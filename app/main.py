"""Application entry point bootstrap for Personal PDF Suite (Linux Edition)."""

from __future__ import annotations

import argparse
import sys

import pymupdf

from app import APP_NAME, __version__
from app.core.fonts import available_ui_fonts


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="personal-pdf-suite", description=APP_NAME)
    parser.add_argument("--version", action="store_true", help="Print version and exit.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify MuPDF, Qt6, and font discovery readiness without opening a GUI window.",
    )
    parser.add_argument("file", nargs="?", help="Optional PDF path to open (GUI lands in M3).")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.version:
        print(f"{APP_NAME} v{__version__}")
        return 0
    if args.check:
        import PySide6  # noqa: F401

        font_count = len(available_ui_fonts())
        mupdf_info = (pymupdf.__doc__ or "PyMuPDF").splitlines()[0]
        print(f"{APP_NAME} v{__version__} | {mupdf_info} | PySide6 ready | fonts={font_count}")
        return 0

    print(
        f"{APP_NAME} v{__version__}: core modules are ready. "
        "The Qt6 MainWindow UI is scheduled for Milestone M3 (see docs/MILESTONES.md)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
