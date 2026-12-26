# Personal PDF Suite (Linux) — Active Backlog

> **AI agents:** read [AGENTS.md](AGENTS.md) first. Keep every item small enough to land in 1–2 single-purpose commits with tests.

Current Milestone: **M1 — Foundation & Core Document Operations** (in progress).
Windows Reference Baseline: `personal-pdf-windows` @ `488fa0a`.

## Next Up (Small Tasks)

- [ ] **LNX-001** (M1) Port remaining helpers in `app/core/document_ops.py`: `flatten_forms`, `apply_bates_numbering`, `strip_bates_from_doc`, `apply_bates_to_doc`, `normalize_bates_config`, `extract_clean_text`, `export_page_image`.
- [ ] **LNX-002** (M1) Add Linux XDG config/cache path helper (`app/core/platform_paths.py`) honoring `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`.
- [ ] **LNX-003** (M2) Port `app/core/pdf_engine.py` core read/render/search/TOC methods with synthetic Indian-named sample PDF (`create_sample_pdf_bytes`).
- [ ] **LNX-004** (M2) Port vector in-place text editing, reflow, and burn-in pipeline in `app/core/pdf_engine.py`.
- [ ] **LNX-005** (M3) Port `app/ui/theme.py` and `app/ui/icons.py` plus SVG icon assets (verify no personal data).
- [ ] **LNX-006** (M3) Port `app/ui/floating_bar.py`, `app/ui/text_editor.py`, `app/ui/sidebar.py`, `app/ui/ribbon.py`.
- [ ] **LNX-007** (M3) Port `app/ui/page_widget.py` and `app/ui/main_window.py` with Linux branding (`Personal PDF Suite — Linux Edition`) and `QDesktopServices` / `xdg-open` verification.
- [ ] **LNX-008** (M4) Port `app/ui/dialogs.py`, including CUPS-ready `PdfPrintDialog` (without Windows `OleInitialize`), plus Windows **BUG-043**, **FEAT-040**, **FEAT-041**.
- [ ] **LNX-009** (M5) Add `assets/personal-pdf-suite.desktop`, PyInstaller spec for Linux, and AppImage build step in `.github/workflows/build-linux.yml`.

## Completed in Initial Setup

*(Updated with commit hashes at the end of this session.)*
