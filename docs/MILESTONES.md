# Milestones — Personal PDF Suite (Linux Edition)

This roadmap sequences the full feature-parity port from [Personal PDF Suite — Windows Edition](https://github.com/NaveenKumarYeluri/personal-pdf-windows) (baseline **`71cd250`**) into clean, testable Linux milestones.

For the 32 PdfCraft-inspired feature milestones (**`MS-001`..`MS-032`**, FM1–FM8), see [FEATURE_MILESTONES.md](FEATURE_MILESTONES.md).

```mermaid
flowchart LR
    M0["M0: Docs, Privacy & CI"] --> M1["M1: Core Ops & Linux Fonts"]
    M1 --> M2["M2: PDF Engine & Text Editing"]
    M2 --> M3["M3: Viewer & Annotation UI"]
    M3 --> M4["M4: Dialogs, Print & Parity Polish"]
    M4 --> M5["M5: Arch PKGBUILD & AppImage Release"]
    M5 --> M6["M6: PdfCraft Features (MS-001..032)"]
```

## M0 — Documentation, Privacy & CI Scaffold
**Status:** Done (initial session)
- [x] Harden `.gitignore` to exclude personal data, signatures, credentials, and build outputs.
- [x] Add `pyproject.toml`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, `BACKLOG.md`.
- [x] Add `docs/MILESTONES.md`, `docs/BUGS.md`, `docs/WINDOWS_PARITY.md`, `docs/ARCHITECTURE.md`, `docs/GIT_AND_PRIVACY.md`, `docs/CI_AND_BUILDS.md`, `CONTRIBUTING.md`.
- [x] Upgrade `.github/workflows/build-linux.yml` to build and test inside `archlinux:latest` with `xvfb` and `pacman`.

## M1 — Foundation, Linux Fonts & Core Document Operations
**Status:** Done
- [x] `app/core/models.py` — cross-platform dataclasses for text blocks, edits, ink, shapes, markups, notes, stamps, whiteouts, redactions, search hits.
- [x] `app/core/ligatures.py` — `heal_pdf_text` with `?` safety invariant and non-string guard.
- [x] `app/core/fonts.py` — Linux `fontconfig` (`fc-list`) discovery, open-source font catalog, Windows-to-Linux alias mapping, MuPDF CSS `@font-face` archive builder, ToUnicode CMap repair.
- [x] `app/core/signature.py` — adaptive paper background removal and typed signature PNG generator using Linux font lookup.
- [x] `app/core/document_ops.py` — full parity (`PageOp`, split, merge, organize with Bates preservation, watermark, Bates OCG, metadata, AES-256 encrypt, flatten forms, export image/text, `write_bytes_atomic`).
- [x] `app/core/platform_paths.py` — XDG Base Directory helpers (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`).
- [x] Synthetic unit tests in `tests/test_core_engine.py` using Indian sample names (no real PDFs or signatures).

**Exit criteria:** All M1 core tests pass on GitHub Actions (`archlinux:latest`).

## M2 — PDF Engine, Vector Text Editing & Reflow
**Status:** Almost Done (Word-Flow helpers queued as **LNX-004b**)
- [x] Port `PDFDocumentEngine` preview/cache lifecycle, RGB/RGBA & thumbnail rendering, links, forms, Bates/sticky-note lifting, encryption, and snapshots.
- [x] Synthetic `create_sample_pdf_bytes()` using fictional Indian author/document examples (*Priya Nair — Project Kaveri Quarterly Review*).
- [x] Full-text search (`compile_text_pattern`, ligature-healed hits, case-sensitive & whole-word) and clamped `get_toc()`.
- [x] Structural text block extraction with ligature healing and Linux font resolution.
- [x] In-place vector text editing (`insert_htmlbox` / `Story` + redaction + ToUnicode repair), paragraph reflow, and regex find/replace.
- [x] Annotations/markups/stamps/whiteout/true redaction burn-in pipeline (`build_final_pdf_bytes`, `apply_pending_redactions`).
- [ ] Port Word-Flow helpers (`WordFlowDocument`, `build_word_flow_document`, `plan_word_flow_edits`, `build_pdf_from_word_flow_html`) — **LNX-004b**.
- [ ] Port `tests/test_text_editing_and_reflow.py` using generated PDFs only (core tests already in `tests/test_pdf_engine.py`).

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
- [ ] Verify every base-port row in [WINDOWS_PARITY.md](WINDOWS_PARITY.md) is marked `Ported` or `Linux N/A`.

**Exit criteria:** 100% feature parity with base Windows edition (`488fa0a`).

## M5 — Linux Packaging & Release Automation (GitHub Actions Only)
**Status:** Planned
- [ ] Add `assets/personal-pdf-suite.desktop`, Linux app icon PNG/SVG, and AppStream metadata.
- [ ] Add PyInstaller Linux spec (`personal_pdf_linux.spec`).
- [ ] Build **both** portable `.AppImage` and Arch Linux `PKGBUILD` (`.pkg.tar.zst`) artifacts exclusively via GitHub Actions (`archlinux:latest`).
- [ ] Finalize Arch Linux `PKGBUILD` pointing to tagged release source/checksums.
- [ ] Tag `v2.0.0-linux` once verified on Wayland and X11.

## M6 — PdfCraft Feature Milestones (`MS-001`..`MS-032`)
**Status:** Queued (Windows `71cd250` already completed FM1 & FM2: `MS-001`..`MS-010`)
- [ ] **LNX-010 (FM1 — Navigation, Reading Modes & Command Palette):** Port `MS-001`..`MS-005` (`f5f89f7`, `ade280b`, `6305d1c`, `017e6dc`, `0197609`).
- [ ] **LNX-011 (FM2 — Layers, Attachments, Sanitize, Incremental Save & Optimize):** Port `MS-006`..`MS-010` (`40282c5`, `dde44e1`, `c6605e4`, `2746f34`, `ee96aad`).
- [ ] **LNX-012 (FM3–FM8 — Review, Geometry, Forms, Security, Compare/OCR/Measure, CLI/MCP):** Track and implement `MS-011`..`MS-032` in [FEATURE_MILESTONES.md](FEATURE_MILESTONES.md).

**Exit criteria:** Full parity with Windows `71cd250` (`MS-001`..`MS-010`) plus phased completion of `MS-011`..`MS-032`.
