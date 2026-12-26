# Milestones — Personal PDF Suite (Linux Edition)

This roadmap sequences the full feature-parity port from [Personal PDF Suite — Windows Edition](https://github.com/NaveenKumarYeluri/personal-pdf-windows) (baseline `488fa0a`) into clean, testable Linux milestones.

```mermaid
flowchart LR
    M0["M0: Docs, Privacy & CI"] --> M1["M1: Core Ops & Linux Fonts"]
    M1 --> M2["M2: PDF Engine & Text Editing"]
    M2 --> M3["M3: Viewer & Annotation UI"]
    M3 --> M4["M4: Dialogs, Print & Parity Polish"]
    M4 --> M5["M5: Arch PKGBUILD & AppImage Release"]
```

## M0 — Documentation, Privacy & CI Scaffold
**Status:** Done (initial session)
- [x] Harden `.gitignore` to exclude personal data, signatures, credentials, and build outputs.
- [x] Add `pyproject.toml`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `BACKLOG.md`.
- [x] Add `docs/MILESTONES.md`, `docs/BUGS.md`, `docs/WINDOWS_PARITY.md`, `docs/ARCHITECTURE.md`, `docs/GIT_AND_PRIVACY.md`, `docs/CI_AND_BUILDS.md`, `CONTRIBUTING.md`.
- [x] Upgrade `.github/workflows/build-linux.yml` to run automated pytest checks on Ubuntu with `xvfb` without requiring local builds.

## M1 — Foundation, Linux Fonts & Core Document Operations
**Status:** In Progress
- [x] `app/core/models.py` — cross-platform dataclasses for text blocks, edits, ink, shapes, markups, notes, stamps, whiteouts, redactions, search hits.
- [x] `app/core/ligatures.py` — `heal_pdf_text` with `?` safety invariant and non-string guard.
- [x] `app/core/fonts.py` — Linux `fontconfig` (`fc-list`) discovery, open-source font catalog, Windows-to-Linux alias mapping, MuPDF CSS `@font-face` archive builder, ToUnicode CMap repair.
- [x] `app/core/signature.py` — adaptive paper background removal and typed signature PNG generator using Linux font lookup.
- [x] `app/core/document_ops.py` (slice 1) — `PageOp`, `parse_page_ranges`, `split_pdf_by_ranges`, `split_pdf_every_n`, `merge_pdfs`, `organize_pages`, `apply_watermark`, `get_metadata`, `update_metadata`, `encrypt_pdf_aes256`, `write_bytes_atomic`.
- [x] Synthetic unit tests in `tests/test_core_engine.py` using Indian sample names (no real PDFs or signatures).
- [ ] `app/core/document_ops.py` (slice 2) — `normalize_bates_config`, `format_bates_label`, `apply_bates_to_doc`, `strip_bates_from_doc`, `apply_bates_numbering`, `flatten_forms`, `extract_clean_text`, `export_page_image`.
- [ ] `app/core/platform_paths.py` — XDG Base Directory helpers (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`).

**Exit criteria:** All M1 core tests pass locally and on GitHub Actions (`ubuntu-latest`).

## M2 — PDF Engine, Vector Text Editing & Reflow
**Status:** Planned
- [ ] Port `PDFDocumentEngine` preview/export document lifecycle and caching.
- [ ] Structural text block extraction with ligature healing and Linux font resolution.
- [ ] In-place vector text editing (`insert_htmlbox` / `Story` + redaction + ToUnicode repair).
- [ ] Paragraph reflow, Word-Flow continuous editing, full-text search, regex find/replace.
- [ ] Annotations/markups/stamps/whiteout/true redaction burn-in pipeline.
- [ ] Synthetic `create_sample_pdf_bytes()` using fictional Indian author/document examples (e.g., *Priya Nair — Quarterly Architecture Review*).
- [ ] Port `tests/test_text_editing_and_reflow.py` using generated PDFs only.

**Exit criteria:** All engine, reflow, redaction, and search tests pass in CI with zero personal fixtures.

## M3 — Native Qt6 Viewer, Canvas & Navigation UI
**Status:** Planned
- [ ] Port `app/ui/theme.py` (light/dark QSS) and `app/ui/icons.py` (HiDPI SVG icon cache + non-personal SVG assets).
- [ ] Port `app/ui/floating_bar.py` and `app/ui/text_editor.py` (`InPlaceTextEditor`).
- [ ] Port `app/ui/sidebar.py` (`Pages`, `Outline`, `Notes` with live counts, filters, tooltips, shortcuts, context menus).
- [ ] Port `app/ui/ribbon.py` (compact top bar, tabs, zoom/page/search controls, mode toolbars; preserve `context_groups()` labels).
- [ ] Port `app/ui/page_widget.py` (`PDFPageWidget` rendering, overlays, selection, drag/rotate/resize).
- [ ] Port `app/ui/main_window.py` (`MainWindow`, `DocumentTab`, undo/redo, tabs/context menus, recent files, shortcuts, save/reload/export, Wayland/X11 + `QDesktopServices` links).

**Exit criteria:** Headless `xvfb` GUI tests (`tests/test_gui_app.py`) pass on GitHub Actions.

## M4 — Dialogs, CUPS Printing & Windows Parity Polish
**Status:** Planned
- [ ] Port all dialogs from `app/ui/dialogs.py`: `OrganizerDialog`, `SignatureDialog`, `WatermarkDialog`, `StampPropertiesDialog`, `OverlayTransformDialog`, `BatesDialog`, `SplitDialog`, `MergeDialog`, `ProtectDialog`, `MetadataDialog`, `StickyNoteDialog`, `WordFlowDialog`, `FindReplaceDialog`.
- [ ] Adapt `PdfPrintDialog` for Linux (CUPS via Qt6 `QPrinter`, no Windows `OleInitialize`, plus `Save as PDF File...`).
- [ ] Implement open upstream Windows items: **BUG-043**, **FEAT-040**, **FEAT-041**.
- [ ] Verify every row in [WINDOWS_PARITY.md](WINDOWS_PARITY.md) is marked `Ported` or `Linux N/A`.

**Exit criteria:** 100% feature parity with Windows baseline `488fa0a` plus any subsequent upstream additions.

## M5 — Linux Packaging & Release Automation (GitHub Actions Only)
**Status:** Planned
- [ ] Add `assets/personal-pdf-suite.desktop`, Linux app icon PNG/SVG, and AppStream metadata.
- [ ] Add PyInstaller Linux spec (`personal_pdf_linux.spec`).
- [ ] Build portable `.AppImage` artifact exclusively via GitHub Actions.
- [ ] Finalize Arch Linux `PKGBUILD` pointing to tagged release source/checksums.
- [ ] Add optional Arch container smoke test job in GitHub Actions (`archlinux:latest`).
- [ ] Tag `v2.0.0-linux` once verified on Wayland and X11.
