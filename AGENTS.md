# AGENTS.md — Personal PDF Suite (Linux Edition)

Native Linux desktop PDF viewer/editor built with **Python 3.13 + PySide6 (Qt 6) + PyMuPDF (MuPDF)**, targeting **Arch Linux** and major desktop Linux distributions (Wayland & X11).

**Upstream Reference (Windows Edition):** https://github.com/NaveenKumarYeluri/personal-pdf-windows (baseline audited commit: **`71cd250`**).

## Low-Token Onboarding (Read Order)
1. Read this file first.
2. Read [docs/MILESTONES.md](docs/MILESTONES.md) — **single source of truth** for the task queue (`LNX-xxx`, `MS-001`..`MS-130`), Windows parity, and bugs.
3. Check specialist docs only when needed:
   - Architecture & OS adaptation layer: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
   - Commit rules, privacy, Indian naming: [docs/GIT_AND_PRIVACY.md](docs/GIT_AND_PRIVACY.md)
   - GitHub Actions builds vs local checks: [docs/CI_AND_BUILDS.md](docs/CI_AND_BUILDS.md)
4. Open **only** the target source file and line range needed; do not re-audit the whole repository.

## Module Map
- `app/__init__.py` — package metadata (`Personal PDF Suite — Linux Edition`).
- `app/main.py` — Qt6 entry point launching `MainWindow(initial_file=...)`, plus `--version` / `--check` headless probes.
- `app/core/models.py` — dataclasses (`RectTuple`, `TextBlock`, `TextEditOp`, `InkStroke`, `ShapeItem`, `TextMarkup`, `REVIEW_STATUSES`, `StickyNote` with `status`/`replies`, `FloatingTextBox`, `StampItem`, `WhiteoutBox`, `RedactionBox`, `SearchHit`, `MeasurementItem`).
- `app/core/ligatures.py` — `heal_pdf_text` (broken ToUnicode CMap & ligature repair; preserves literal `?`).
- `app/core/fonts.py` — Linux `fontconfig` (`fc-list`) & directory font discovery, Windows-to-Linux alias mapping (`Calibri -> Carlito/Liberation Sans`, `Cambria -> Caladea/Liberation Serif`, etc.), MuPDF CSS `@font-face` archive builder, `repair_pdf_tounicode_cmaps`.
- `app/core/signature.py` — adaptive paper background removal & typed signature PNG rendering via Linux-compatible font lookup.
- `app/core/document_ops.py` — split, merge, organize (`PageOp`), watermark, Bates OCG, metadata, AES-256 encrypt, flatten forms, export image/text, `write_bytes_atomic`, embedded attachments (`list_attachments`, `extract_attachment`, `add_attachment`, `remove_attachment`), `sanitize_pdf`, `optimize_pdf`, `set_toc_entries`, page geometry (`crop_pages`, `get_page_boxes`, `set_page_box`, `PAGE_SIZE_PRESETS`, `resize_pages`, `impose_pages`), form data (`export_form_data`, `import_form_data`, `get_form_field_details`, `update_form_field_properties`, `add_form_field`, `reset_form_fields`, `find_missing_required_fields`), security (`search_and_redact_pdf`, `REDACTION_PATTERN_PRESETS`, `inspect_digital_signatures`, `is_pkcs12_signing_available`, `sign_pdf_pkcs12`, `inspect_security`, `unlock_pdf`), compare/OCR/measure (`compare_pdfs`, `detect_image_only_pages`, `is_tesseract_available`, `ocr_pdf_tesseract`, `measure_distance`, `measure_polyline_perimeter`, `measure_polygon_area`, `export_measurements_csv`), audit/exports (`audit_pdf_fonts`, `list_embedded_images`, `extract_embedded_images`, `list_links`, `add_link`, `remove_link`, `export_annotations_summary`, `import_text_annotations_json`, `export_toc_json`, `export_toc_markdown`, `import_toc_json`, `auto_generate_toc`, `list_redaction_hits`, `remove_bates_numbering`), M11–M13 utilities (`run_pdf_preflight`, `get_page_labels`/`set_page_labels`/`get_page_label_rules`, `interleave_pdfs`, `detect_blank_pages`/`remove_blank_pages`, `compute_document_stats`, `stamp_pages_text`, `burst_pdf_pages`, `convert_pdf_grayscale`, `reverse_pdf_pages`, `flatten_pdf_all`, `extract_pdf_pages`, `duplicate_pdf_pages`, `insert_blank_pages`, `export_images_zip`, `export_text_markdown`, `add_page_margins`, `strip_pdf_metadata`, `verify_pdf_integrity`), M14–M16 utilities (`get_page_dimensions_report`, `strip_pdf_links`/`strip_pdf_annotations`/`strip_pdf_outline`, `compute_keyword_counts`, `find_pages_matching`, `split_pdf_by_keyword`, `get_pdf_version`, `compute_pdf_fingerprint`, `verify_redactions_absent`, `audit_pdf_outline`, `audit_image_dpis`, `export_page_range_text`, `list_text_annotations`, `export_page_tables_csv`, `export_metadata_json`/`import_metadata_json`, `rotate_pages_by_range`, `summarize_pdf_quick`, `title_from_filename`, `export_links_report`, `delete_pages_by_range`), M17–M18 utilities (`audit_form_fields`, `export_form_summary_csv`, `normalize_page_sizes`, `split_pdf_into_n_parts`, `cleanup_and_optimize_pdf`, `export_toc_html`, `export_full_audit_report`, `diff_pdf_text`, `normalize_outline_hierarchy`, `images_to_pdf`, `build_contact_sheet_pdf`, `export_pages_jsonl`, `redact_metadata_fields`, `classify_page_colors`).
- `app/core/platform_paths.py` — Linux XDG Base Directory helpers (`XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`).
- `app/core/automation.py` — zero-Qt shared automation tool registry (`ToolSpec`, `TOOL_REGISTRY`, `list_tools`, `execute_tool`; 61 tools incl. preflight/stats/grayscale/verify/margins/strip-meta/export-md/page-info/keywords/fingerprint/summary/rotate-range/delete-range/export-links/tables-csv/meta-export/audit-forms/forms-csv/normalize-sizes/split-parts/full-audit/toc-html/text-diff/normalize-toc/images-to-pdf/contact-sheet/pages-jsonl/classify-colors).
- `app/cli.py` — zero-Qt headless CLI (`python -m app.cli`; 72 subcommands incl. preflight/stats/blank-pages/burst/interleave/grayscale/reverse/flatten/remove-blanks/stamp/images-zip/verify/margins/strip-meta/export-md/label-rules/page-info/keywords/find-pages/strip-links/strip-annots/strip-toc/fingerprint/verify-redact/audit-outline/image-dpis/range-text/summary/rotate-range/delete-range/export-links/tables-csv/meta-export/audit-forms/forms-csv/normalize-sizes/split-parts/full-audit/toc-html/text-diff/normalize-toc/images-to-pdf/contact-sheet/pages-jsonl/classify-colors).
- `app/mcp_server.py` — opt-in local stdio MCP server (`handle_request`, `serve_stdio`, JSON-RPC 2.0).
- `app/core/pdf_engine.py` — `PDFDocumentEngine` preview/cache, RGB/RGBA & thumbnail render, healed search, logical page labels (`get_page_labels`), OCG layers (`get_layers`, `set_layer_visible`), TOC clamping, links, forms, snapshots, text block extraction, vector in-place edit/reflow, find/replace, overlay burn-in, permanent redactions, incremental save (`build_incremental_pdf_bytes`), annotation `/AP` repair (`ensure_annotation_appearance_streams`) + sticky-note status/reply metadata persistence, `create_sample_pdf_bytes`, Word-Flow helpers (`WordFlowDocument`, `build_word_flow_document`, `plan_word_flow_edits`, `build_pdf_from_word_flow_html`).
- `app/ui/` — *(base phase + `MS-001`..`MS-130` ported)* `theme.py` (light/dark QSS + `ACCENT_PRESETS`), `icons.py` (HiDPI SVG icon cache, `make_icon`, `make_eraser_cursor`), `floating_bar.py` (`FloatingFormatBar`), `text_editor.py` (`InPlaceTextEditor`), `sidebar.py` (`SidebarPanel` Pages/Outline/Notes/Layers with logical page labels, OCG toggles, threaded replies, review status and category/status filtering), `ribbon.py` (`RibbonHeader`, `SelectionPropertiesBar`, `RibbonGroup`, `LeftToolsRail`, logical page-label tooltip), `page_widget.py` (`PDFPageWidget`, inverted dark-page rendering, sticky-note replies/status), `main_window.py` (`MainWindow`, `DocumentTab`, command palette `Ctrl+K`, two-up/cover-page spread, inverted reading, zoom-fit persistence, logical page labels, Attachments/Sanitize/Optimize/Outline/Page Geometry/Form Data/Form Field dialogs, reset/validate form actions, Search & Redact/signature/security/compare/OCR/measurements/export-images/document-audit/annotations-summary/page-info/strip-links/annotations/bookmarks/range-rotate/delete/links-metadata-tables export actions, form-audit/full-audit/cleanup-optimize/split-parts/normalize-sizes/text-diff/contact-sheet/color-classify/normalize-bookmarks/pages-jsonl actions, incremental save), and `dialogs.py` (14 base dialogs with Linux font fallbacks, FEAT-041 extract count, WIN-BUG-043 split guard, `CommandPaletteDialog` with BUG-047 query guard, `AttachmentsDialog`, `SanitizeDialog`, `OptimizeDialog`, `OutlineEditorDialog`, `CropPagesDialog`, `PageBoxesDialog`, `ResizePagesDialog`, `FormFieldPropertiesDialog`, `AddFormFieldDialog`, `SearchRedactDialog`, `CompareDialog`, `SecurityDialog`, `SignaturesDialog`, `MeasurementsDialog`, `ExportImagesDialog`, `DocumentAuditDialog`, `AnnotationSummaryDialog`, `PreflightDialog`, `InterleaveDialog`, `PageLabelsDialog`, `CornerStampDialog`, `ExtractPagesDialog`, `AddMarginsDialog`, `PageInfoDialog`, `StickyNoteDialog` replies/review status with BUG-049 guards, CUPS-ready `PdfPrintDialog` with 2-up/4-up/booklet imposition and no Windows `OleInitialize`).
- `assets/` — non-personal chevron SVGs + `app-icon.png` / `app-icon.svg` window icon; `personal-pdf-suite.desktop`, `personal-pdf-suite.metainfo.xml` (AppStream), and `personal-pdf-suite.{png,svg}` install icons.
- `assets/icons/` — non-personal chevron SVG assets (`chevron-{down,up}-{light,dark}.svg`) referenced by `theme.py`.
- `personal-pdf-suite.spec` — PyInstaller onedir spec (assets + PyMuPDF data, hidden imports, excludes).
- `packaging/` — `AppRun` (AppImage entry point), `appimage-launcher.sh` (AppDir `usr/bin` wrapper), `launcher.sh` (Arch `/usr/bin/personal-pdf-suite` wrapper).
- `PKGBUILD` — Arch Linux package (`0.1.0`, MIT, depends `pyside6` + `qt6-svg`) installing sources under `/usr/lib/personal-pdf-suite`, launcher, desktop entry, AppStream metadata, and hicolor icons.
- `tests/test_core_engine.py` — unit tests for `models`, `ligatures`, `fonts`, `signature`, `document_ops`, `platform_paths` using **programmatically generated synthetic fixtures with Indian names**.
- `tests/test_pdf_engine.py` — unit tests for `PDFDocumentEngine` read, render, search, TOC, links, forms, encryption, snapshots, text edits, reflow, find/replace, burn-in, redactions, and Word-Flow helpers.
- `tests/test_ui_theme_icons.py` — headless tests for `theme.py` stylesheets and `icons.py` rendering/cache.
- `tests/test_ui_widgets.py` — headless tests for `floating_bar.py`, `text_editor.py`, `sidebar.py`, and `ribbon.py`.
- `tests/test_gui_window.py` — headless tests for `MainWindow`/`DocumentTab`, `PDFPageWidget`, and `app.main` launch (generated fixtures only).
- `tests/_pdf_fixtures.py` — programmatic 13-page / 20-image rich synthetic PDF fixture helper (centered headings, inline bold, link, dark code box, TOC; fictional Indian names only).
- `tests/test_gui_app.py` — ported headless GUI end-to-end suite (281 tests) covering all dialogs, layers/attachments/sanitize/optimize/incremental save, replies/review status/outline editor, page geometry/imposition, form data/properties/creation, printing, overlays, Word-Flow, Organizer/Split guards, dedicated M9–M18 dialogs/actions, and Linux font/alias behavior.
- `tests/test_text_editing_and_reflow.py` — ported text editing, font/color fidelity, reflow, find/replace, Word-Flow, split-to-fit, and redaction suite (29 tests) using generated fixtures.

## Non-Negotiable Rules
1. **Small commits always**: One logical fix, feature, doc, or test per commit (`feat(scope): ...`, `fix(scope): ...`, `docs(scope): ...`, `test(scope): ...`, `chore(scope): ...`). Never bundle unrelated modules into one commit.
2. **Zero personal data in git**: Never copy `test-docs/`, real PDFs, scanned signatures (e.g., `Sign.jpg`), emails, API keys, or hardcoded personal absolute paths into this repo. Rely on `.gitignore` and generate fixtures in code.
3. **Indian names everywhere possible**: Use fictional Indian names in docs, sample PDFs, test cases, default placeholders, and commit examples (e.g., *Aarav Sharma*, *Priya Nair*, *Rohan Verma*, *Ananya Iyer*, *Vikram Patel*, *Meera Deshmukh*, *Kabir Reddy*, *Sneha Kulkarni*).
4. **GitHub Actions Arch Linux builds only**: Do **not** run heavy packaging (`pyinstaller`, `appimagetool`, `makepkg`) locally. Use GitHub Actions ([.github/workflows/build-linux.yml](.github/workflows/build-linux.yml), running in `archlinux:latest`) for full builds/artifacts. Only run **light** checks locally (`pytest` on core/targeted tests, `python -m compileall`, `git status`).
5. **Local commits unless asked to push**: Make commits locally; push to remote only when the user explicitly requests it.
6. **Sync with Windows reference**: When porting a feature or fix from `personal-pdf-windows`, cite the Windows commit hash or ID (`BUG-xxx` / `FEAT-xxx` / `MS-xxx`) in [docs/MILESTONES.md](docs/MILESTONES.md).
7. **Always use latest software & action versions**: Keep builds on the latest stable runtimes, packages, and GitHub Actions (e.g., `archlinux:latest`, `pacman -Syu`, and Node 24+ actions such as `actions/checkout@v7` and `actions/upload-artifact@v7` — never deprecated Node 20 actions like `actions/checkout@v4`).

## Light Arch Linux Commands
- Core unit tests: `pytest -v tests/test_core_engine.py`
- Targeted test: `pytest -v tests/test_core_engine.py -k "<pattern>"`
- Offscreen GUI test: `QT_QPA_PLATFORM=offscreen pytest -o faulthandler_timeout=15 -v`
- Syntax check: `python -m compileall -q app tests`
- Smoke probe: `python -m app.main --check`
- Packaging metadata validation: `desktop-file-validate assets/personal-pdf-suite.desktop`, `appstreamcli validate --no-net --override=cid-desktopapp-is-not-rdns=pedantic assets/personal-pdf-suite.metainfo.xml`, `sh -n packaging/* && bash -n PKGBUILD`
- Git check: `git status --short && git log -n 10 --oneline`

## Hard Invariants (Carried Over from Windows Edition)
- **PyMuPDF cleanup**: Always wrap `pymupdf.open(...)` in `try ... finally: doc.close()`.
- **Strict numeric validation**: Reject `bool`, `None`, and non-finite floats (`math.isfinite`) for page counts, DPI, angles, opacity, Bates config, and thresholds.
- **Safe document stems**: Always route filenames through `_clean_pdf_stem(name)` (falls back to `"document"` for blank, non-string, or `".pdf"`).
- **Safe color fallback**: Guard invalid hex color strings and fall back to black (`#000000`).
- **Preserve literal `?` in text healing**: `_BAD_STRICT` in `ligatures.py` excludes `?` so URLs and prose questions are never corrupted.
- **Single-page invariant**: Never allow deleting the last remaining page in organizer or sidebar.
- **Linux-native paths & fonts**: Use `fontconfig` (`fc-list`) + Linux font directories + open-source font fallbacks (`ttf-liberation`, `ttf-dejavu`, `noto-fonts`, `ttf-carlito`, `ttf-caladea`). Never import OS-specific Windows modules or hardcode non-Linux font paths.
- **Mocking `QMenu.exec` in PySide6 tests**: Subclass `QMenu` with `def exec(self, *a, **kw): ...` instead of `monkeypatch.setattr(QMenu, "exec", ...)`, which silently fails on overloaded C++ signatures.
- **Tab tooltips & ribbon labels**: When UI modules are ported (M3+), preserve `RibbonHeader.context_groups()` labels and update tab tooltips via `_update_tab_tooltip`.

## Mandatory Session End Checklist
1. Verify light tests pass for every code change committed.
2. Confirm `git status` is clean and no personal data or build artifacts are staged.
3. Update [docs/MILESTONES.md](docs/MILESTONES.md) with exact commit hashes for completed tasks, features, and bugs.
4. Keep `AGENTS.md` concise; update only when module layout, commands, or invariants change.
