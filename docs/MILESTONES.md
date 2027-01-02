# Personal PDF Suite (Linux Edition) — Master Milestones, Parity & Bug Tracker

> **Single Source of Truth:** This document replaces separate backlog, parity, feature-milestone, and bug files so AI agents and contributors only need to read and update **one** tracker per session.

- **Upstream Windows Reference:** [personal-pdf-windows](https://github.com/NaveenKumarYeluri/personal-pdf-windows) (audited at **`71cd250`**; later milestones `MS-081`..`MS-110` synced from **`4242d8f`**, `MS-111`..`MS-130` from **`9aa1486`**)
- **Feature Reference:** [storytold/pdfcraft](https://github.com/storytold/pdfcraft) (offline-first, zero telemetry)
- **Execution Order:** **(1) Completed Core** -> **(2) Phase 1: Existing Windows Base App (`488fa0a`)** -> **(3) Phase 2: Newly Added Windows Features (`71cd250`, `MS-001`..`MS-010`)** -> **(4) Phase 3: PdfCraft Features (`MS-011`..`MS-080`)** -> **(5) Phase 4: Upstream M14–M16 (`MS-081`..`MS-110`)** -> **(6) Phase 5: Upstream M17–M18 (`MS-111`..`MS-130`)**.

> **Update Rule:** When completing a task, flip `[ ]` to `[x]`, append the exact Linux commit hash (e.g., ``(`abc1234`)``), and mirror bug fixes in the **Bugs** section below.

---

## Completed Foundation & Core Engine (`M0`–`M2` Core)

- [x] **M0 — Docs, Privacy & Arch CI Scaffold:** Hardened `.gitignore`, `pyproject.toml`, onboarding guides, and `archlinux:latest` CI workflow using `pacman`, `xvfb-run`, and Node 24+ actions (`f5b738c`..`23e420c`).
- [x] **M1 — Foundation, Linux Fonts & Core Document Ops (`LNX-001`, `LNX-002`):**
  - `app/core/models.py` (`aabfec5`) — cross-platform PDF/annotation dataclasses
  - `app/core/ligatures.py` (`ee437d3`) — `heal_pdf_text` with `?`-preservation & non-string guard
  - `app/core/fonts.py` (`8ed8208`, `98829c4`) — Linux `fontconfig` (`fc-list`), open-source catalog, alias mapping, ToUnicode repair
  - `app/core/signature.py` (`1315d2f`) — adaptive paper ink removal & Linux typed signature PNG
  - `app/core/document_ops.py` (`248ffe4`, `52734e3`) — split, merge, organize (with Bates preservation), watermark, Bates OCG, metadata, AES-256 encrypt, flatten forms, export image/text, `write_bytes_atomic`
  - `app/core/platform_paths.py` (`b737b71`) — XDG Base Directory helpers
  - `app/main.py` (`2391381`) — `--version` and `--check` probes
  - `tests/test_core_engine.py` (`2e6df10`, `93f2296`) — 10 synthetic unit tests using Indian names
- [x] **M2 Core — PDF Engine, Vector Text Editing & Burn-In (`LNX-003`, `LNX-004`):**
  - `app/core/pdf_engine.py` (`a34b7f8`, `9ac9aa8`, `5c7bf63`) — preview/cache, RGB/RGBA & thumbnail render, healed search, clamped `get_toc()`, links, AcroForms, Bates/sticky-note lift, AES-256 auth, snapshots, `create_sample_pdf_bytes()` (*Project Kaveri* by *Priya Nair*), HTML split/measure, text block extraction, vector in-place edit/reflow, find/replace, overlay burn-in, permanent redactions
  - `tests/test_pdf_engine.py` (`dd744fd`, `c9940e2`) — 10 synthetic engine tests (20 total passing)

---

## Phase 1 — Existing Windows Base App (`488fa0a`)

Finish full parity with the base Windows desktop application first, using Linux-native adaptations (`fontconfig`, XDG paths, `QDesktopServices`/`xdg-open`, CUPS printing, Wayland & X11):

- [x] **LNX-004b** *(M2 Finish)* Port Word-Flow helpers in `app/core/pdf_engine.py` (`WordFlowDocument`, `build_word_flow_document`, `_prepare_word_flow_html_and_archive`, `_parse_qt_body_chunks`, `plan_word_flow_edits`, `build_pdf_from_word_flow_html`) + synthetic unit tests. *(Win: `71cd250`) — `d12d44c` (helpers), `855d276` (tests)*
- [x] **LNX-005** *(M3)* Port `app/ui/theme.py` (light/dark QSS) and `app/ui/icons.py` (HiDPI SVG icon cache + non-personal SVG assets). *(Win: `71cd250`) — `2cdfaf2` (theme+icons+assets), `9a2ce34` (tests)*
- [x] **LNX-006** *(M3)* Port `app/ui/floating_bar.py`, `app/ui/text_editor.py` (`InPlaceTextEditor`), `app/ui/sidebar.py` (`Pages`, `Outline`, `Notes` with count badges, live filters, tooltips, `F2`/`Delete` shortcuts, context menus), and `app/ui/ribbon.py` (keep `RibbonHeader.context_groups()` labels identical to Windows). *(Win: `488fa0a` base phase + bug guards `83744ec`, `c32ee93`, `73be7d4`; sidebar Layers/OCG tab & logical page labels remain in `MS-004`/`MS-006`) — `263d431` (floating bar), `8d83c39` (text editor), `a349945` (sidebar), `153ffbf` (ribbon/rail), `4f1b76e` (58 tests)*
- [x] **LNX-007** *(M3)* Port `app/ui/page_widget.py` and `app/ui/main_window.py` (Linux branding `"Personal PDF Suite — Linux Edition"`, XDG/`QSettings`, tabs/context menus, reopen closed tab `Ctrl+Shift+T`, reload from disk, undo/redo, recent files, shortcuts, `QDesktopServices`/`xdg-open`, Wayland & X11). Wire `app/main.py` to launch `MainWindow`. *(Win: `488fa0a`; `assets/app-icon.png`/`.svg` + PNG-first icon + Linux font defaults)* — `5e1efa9` (page widget), `0adfdf9` (main window + launcher + icons), `6c197b4` (base dialogs vendored for imports; Linux adaptation in LNX-008), `955d1bc` (QApplication reuse + `_clean_pdf_stem` export stems), `eb8705d` (44 headless tests in `tests/test_gui_window.py`)
- [x] **LNX-008** *(M4)* Port `app/ui/dialogs.py` (all 14 base dialogs: `OrganizerDialog`, `SignatureDialog`, `WatermarkDialog`, `StampPropertiesDialog`, `OverlayTransformDialog`, `BatesDialog`, `SplitDialog`, `MergeDialog`, `ProtectDialog`, `MetadataDialog`, `StickyNoteDialog`, `WordFlowDialog`, `FindReplaceDialog`, and CUPS-ready `PdfPrintDialog` **without Windows `OleInitialize`**). Also include:
  - **FEAT-040** (`app/ui/ribbon.py`): extract tiny shared color fallback helper for `QColor(...).isValid()`.
  - **FEAT-041** (`app/ui/dialogs.py`): show selected-page count on `OrganizerDialog` `Extract Selected` button/tooltip.
  - **WIN-BUG-043** (`app/ui/dialogs.py`): guard `SplitDialog.__init__` `total_pages` against `bool`, negative, and non-integer values.
  - Port headless `xvfb` tests: `tests/test_gui_app.py` and `tests/test_text_editing_and_reflow.py` (generated fixtures only — never real PDFs or `Sign.jpg`).
  - *(Win: `71cd250`; M4 guards `e3f6b82`, `88e945a`, `421f956`, `8ec69b4`, `389aa2c`, `f9886f1`, `046bd7b`, `2548a59`, `1acb517`; `629cd21` WIN-BUG-043; `2c63f33` color swatch fallback)* — `43aed9c` (FEAT-040 ribbon + widget tests), `4cff12d` (FEAT-041), `fb240a5` (WIN-BUG-043), `0f03799` (dialogs Linux fonts/CUPS), `00ee5b8` (synthetic PDF fixture + 29 text/reflow tests), `346aa29` (222 headless GUI tests)
- [x] **LNX-009** *(M5 — Packaging)* Add `assets/personal-pdf-suite.desktop`, icon PNG/SVG, AppStream metadata, Linux PyInstaller spec, and GitHub Actions (`archlinux:latest`) build steps for **both** `.AppImage` and Arch Linux `PKGBUILD` (`.pkg.tar.zst`).
  - `assets/personal-pdf-suite.desktop`, `assets/personal-pdf-suite.metainfo.xml` (AppStream `0.1.0`), `assets/personal-pdf-suite.{png,svg}`, and `QApplication.setDesktopFileName("personal-pdf-suite")` (`a68b5b0`).
  - `personal-pdf-suite.spec` onedir PyInstaller build + `packaging/AppRun`, `packaging/appimage-launcher.sh`, `packaging/launcher.sh` (`efbe485`).
  - `PKGBUILD` (`0.1.0`, MIT) install rules for `/usr/lib/personal-pdf-suite`, launcher, desktop entry, AppStream metadata, and hicolor icons (`7beda65`).
  - CI workflow validates metadata/scripts, builds PyInstaller + `Personal-PDF-Suite-Linux-x86_64.AppImage`, builds `.pkg.tar.zst` via `makepkg` as non-root, and uploads both artifacts with `actions/upload-artifact@v7` (`e72e8f9`).

**Phase 1 Exit Criteria:** 100% parity with Windows `488fa0a`, headless `xvfb-run pytest` green, and both `.AppImage` and `.pkg.tar.zst` built via GitHub Actions. *(All base-phase source, tests, and packaging workflow are complete locally as of `e72e8f9`; release artifact verification happens on GitHub Actions.)*

---

## Phase 2 — Newly Added Windows Features (`71cd250`, PdfCraft FM1–FM2)

Already implemented on Windows (`personal-pdf-windows` @ `71cd250`); port directly after Phase 1:

### LNX-010 — FM1: Navigation, Reading Modes & Command Palette
- [x] **MS-001** **Command Palette (`Ctrl+K`)** *(Win: `f5f89f7`; guard `88cf233` BUG-047)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Fuzzy-search and execute any tool, mode switch, dialog, or menu command from the keyboard. — `6c232d9`
- [x] **MS-002** **Two-Up / Spread View Mode** *(Win: `ade280b`)* — `app/ui/main_window.py`
  Side-by-side two-page viewing with optional Cover Page offset toggle (persisted via `QSettings` / XDG config). — `8756367`
- [x] **MS-003** **Dark-Page / Inverted Reading Mode** *(Win: `6305d1c`)* — `app/ui/page_widget.py`, `app/ui/main_window.py`
  Toggleable page-content color inversion for night reading, independent of app UI theme. — `2d4299e`
- [x] **MS-004** **Logical PDF Page Labels** *(Win: `017e6dc`)* — `app/core/pdf_engine.py`, `app/ui/ribbon.py`, `app/ui/sidebar.py`
  Parse and display logical labels (e.g., `i, ii, 1, 2, A-1`) alongside physical page numbers. — `6893de8`
- [x] **MS-005** **Page Fit Mode Persistence** *(Win: `0197609`)* — `app/ui/main_window.py`
  One-click `Fit Width`, `Fit Page`, and `Actual Size (100%)` synced across resizes and saved in XDG preferences. — `42d59ab`
  - `LNX-010` complete (`6c232d9`, `8756367`, `2d4299e`, `6893de8`, `42d59ab`); duplicate rotation call fixed in `aa49884`.

### LNX-011 — FM2: Document Layers, Attachments & Safe Saving
- [x] **MS-006** **Layers (Optional Content / OCG) Sidebar Panel** *(Win: `40282c5`)* — `app/core/pdf_engine.py`, `app/ui/sidebar.py`
  List OCGs, toggle visibility on/off, and re-render pages immediately. — `eefdf3b`
- [x] **MS-007** **Embedded File Attachments Manager** *(Win: `dde44e1`; guards `472ca94` BUG-044, `070ea28` BUG-045, `60c5655` BUG-048)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  Inspect, extract/save, add, and delete embedded files stored inside a PDF. — `0777d00`
- [x] **MS-008** **Sanitize Document Dialog** *(Win: `c6605e4`)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  Selectively strip metadata, JavaScript actions, attachments, and optional annotations with GC rewrite. — `28062d1`
- [x] **MS-009** **Incremental (Fearless) Save Mode** *(Win: `2746f34`)* — `app/core/pdf_engine.py`, `app/ui/main_window.py`
  Append changes (`saveIncr()`) so original raw bytes remain untouched when safe, falling back cleanly to full rewrite when required. — `041150a`
- [x] **MS-010** **Optimize / Compress PDF Dialog** *(Win: `ee96aad`; guard `1f5bd96` BUG-046)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  Downsample oversized embedded images, apply deflate + `garbage=4`, and preview before/after byte size. — `2cf4666`
  - `LNX-011` complete (`eefdf3b`, `0777d00`, `28062d1`, `041150a`, `2cf4666`); Linux adaptation ensures `rewrite_images(dpi_threshold > dpi_target)` and locks layer-number/attachment/optimize numeric guards.

**Phase 2 Exit Criteria:** Full parity with Windows `71cd250` (`MS-001`..`MS-010`) passing under `xvfb-run` in `archlinux:latest`. *(Progress: `LNX-010` and `LNX-011` complete locally (`6c232d9`..`2cf4666`); headless suite 425 passed; CI run pending push.)*

---

## Phase 3 — PdfCraft Features (FM3–FM13; `LNX-012`–`LNX-022` complete)

Planned on both Windows and Linux (100% offline, zero cloud/telemetry):

### FM3 — Review, Threaded Comments & Outlines
- [x] **MS-011** **Threaded Comment Replies** *(Win: `acf6c82`; guard `2c22400` BUG-049)* — `app/core/models.py`, `app/ui/dialogs.py`, `app/ui/sidebar.py`, `app/ui/page_widget.py`
  Threaded replies on `StickyNote` in `StickyNoteDialog` and Notes sidebar; persisted/reopened via BUG-053. — `8ccb64c`
- [x] **MS-012** **Review Status & Notes Filtering** *(Win: `5cd9dea`)* — `app/core/models.py`, `app/ui/sidebar.py` (`None`, `Accepted`, `Rejected`, `Cancelled`, `Completed`)
  Review status badge + category/status dropdown combined with live text filtering. — `1cfab2b`
- [x] **MS-013** **Explicit Annotation Appearance Streams (`/AP`)** *(Win: `9542b9e`)* — `app/core/pdf_engine.py` (faithful rendering in Evince/Okular/Chrome/Acrobat)
  `ensure_annotation_appearance_streams()` updates annotations missing `AP/N` on export. — `3ddf4e9`
- [x] **MS-014** **Full Bookmark / Outline Tree Editor** *(Win: `40f0e0e`)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py` (nested children, indent/outdent, reorder, edit target)
  `set_toc_entries()` normalizes levels/bounds; `OutlineEditorDialog` edits hierarchy. — `2915e0d`
  - `LNX-012` complete (`8ccb64c`, `1cfab2b`, `f162a77`, `3ddf4e9`, `2915e0d`); headless suite 433 passed; BUG-049/BUG-053 guards folded in; CI pending push.

### FM4 — Page Geometry & Print Production
- [x] **MS-015** **Crop Pages Tool** *(Win: `8eec449`; guard `447735a` BUG-061)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  `crop_pages()` margin-based CropBox editing/reset; `CropPagesDialog` scope selection + Reset CropBox. — `710c3ba`
- [x] **MS-016** **Page Boxes Inspector & Editor** *(Win: `2a9beb1`; guards `53883e1` BUG-054, `39900bb` BUG-057, `dd3e828` BUG-062)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py` (`MediaBox`, `CropBox`, `BleedBox`, `TrimBox`, `ArtBox`)
  `get_page_boxes()`/`set_page_box()` with strict finite-rect guards; `PageBoxesDialog` inspect/edit. — `afc93af`
- [x] **MS-017** **Resize / Scale Pages** *(Win: `a7209d8`; guard `56abee1` BUG-059)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py` (A4, Letter, Legal, A3, custom pt)
  `PAGE_SIZE_PRESETS` + `resize_pages()` scaling with aspect preservation; `ResizePagesDialog`. — `fc3274a`
- [x] **MS-018** **Booklet & N-Up Imposition** *(Win: `4e5ee13`; guard `5f0fbf0` BUG-058)* — `app/core/document_ops.py`, `app/ui/dialogs.py` (`PdfPrintDialog` 2-up, 4-up, folded booklet for CUPS/PDF output)
  `impose_pages()` + imposition selector updates preview sheet count. — `1c425fb`
  - `LNX-013` complete (`710c3ba`, `afc93af`, `fc3274a`, `1c425fb`); headless suite 447 passed; BUG-054/057/058/059/061/062 guards folded in; CI pending push.

### FM5 — Interactive Form Authoring & Data Exchange
- [x] **MS-019** **Form Data Import / Export (JSON / FDF / XFDF)** *(Win: `c109aec`; guards `ba39b33` BUG-056, `18c4203` BUG-060)* — `app/core/document_ops.py`, `app/ui/main_window.py`
  `export_form_data()`/`import_form_data()` support JSON, FDF 1.2 (escaped CR/LF), and XFDF via palette actions. — `4d1b24e`
- [x] **MS-020** **Form Field Properties Inspector** *(Win: `077279d`; guard `4c9a0d6` BUG-055)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  `get_form_field_details()`/`update_form_field_properties()` with page/max_len guards; `FormFieldPropertiesDialog`. — `3710807`
- [x] **MS-021** **Interactive Form Authoring** *(Win: `3b1763c`; guard `c8d9f68` BUG-063)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py` (text, checkbox, radio, dropdown, listbox, button, signature)
  `add_form_field()` with strict finite rect guard; `AddFormFieldDialog`. — `de00894`
- [x] **MS-022** **Reset Form & Required-Field Validation** *(Win: `98789b7`; guard `e4d3d8a` BUG-069)* — `app/core/document_ops.py`, `app/ui/main_window.py`
  `reset_form_fields()` (preserves signed signature widgets) + `find_missing_required_fields()` palette actions. — `a130240`
  - `LNX-014` complete (`4d1b24e`, `3710807`, `de00894`, `a130240`); headless suite 458 passed; BUG-055/056/060/063/069 guards folded in; CI pending push.

### FM6 — Deep Security, Redaction & Digital Signatures
- [x] **MS-023** **Search-and-Redact & Multi-Phase Audit** *(Win: `d11206b`; guard `e5dddd9` BUG-066)* — `app/core/document_ops.py`, `app/ui/main_window.py` (text/regex hits, remove underlying content + GC)
  `REDACTION_PATTERN_PRESETS` + `search_and_redact_pdf()` (multi-word regex across lines, metadata stripping) and palette action. — `58e79cf`
- [x] **MS-024** **Digital Signature Inspector & Verification** *(Win: `a5450d3`; guards `f3a763e` BUG-072, `a79cd21` BUG-078)* — `app/core/document_ops.py`, `app/ui/main_window.py` (`/Sig` byte-range & modification check)
  `inspect_digital_signatures()` handles xref and inline `/V` dicts with monotonic ByteRange validation; palette summary. — `f224b7b`
- [x] **MS-025** **Local PKCS#12 (`.pfx`) Digital Signing** *(Win: `d5fa86d`)* — `app/core/document_ops.py`, `app/ui/main_window.py` (opt-in offline `pyhanko` dep; never commit real certs)
  `is_pkcs12_signing_available()` + `sign_pdf_pkcs12()` with temp-file cleanup and graceful missing-backend message. — `93a953e`
- [x] **MS-026** **Security & Permissions Inspector / Unlock Save** *(Win: `c1bf5d7`; guards `39914d9` BUG-064, `7535041` BUG-070)* — `app/core/document_ops.py`, `app/ui/main_window.py`
  `inspect_security()` (raw `/Encrypt /P` read) + `unlock_pdf()` (allows unencrypted PDFs with empty/None password). — `4cd39e9`
  - `LNX-015` complete (`58e79cf`, `f224b7b`, `93a953e`, `4cd39e9`); headless suite 465 passed; BUG-064/066/070/072/078 guards folded in; CI pending push.

### FM7 — Compare, Local OCR & Calibrated Measurements
- [x] **MS-027** **Compare Two PDFs Dialog** *(Win: `7fca69d`; guard `3e8dc9d` BUG-067)* — `app/core/document_ops.py`, `app/ui/main_window.py` (text + visual page-pair diffs)
  `compare_pdfs()` unified text diffs + raster pixel-diff ratios with byte-input/doc cleanup guards; palette action. — `5cc6ce9`
- [x] **MS-028** **Local Offline OCR (Tesseract Backend)** *(Win: `015e24f`; guard `4982015` BUG-068)* — `app/core/document_ops.py`, `app/ui/main_window.py` (opt-in `pacman -S tesseract tesseract-data-eng`, graceful fallback)
  `detect_image_only_pages()`, `is_tesseract_available()`, `ocr_pdf_tesseract()` reusing the open doc; palette action. — `0b5d55e`
- [x] **MS-029** **Calibrated 2D Measurement Tools & CSV Export** *(Win: `27e8a07`; guards `f59f2fe` BUG-065, `8e22319` BUG-080)* — `app/core/models.py`, `app/core/document_ops.py`
  `MeasurementItem`, `measure_distance()`, `measure_polyline_perimeter()`, `measure_polygon_area()`, `export_measurements_csv()` with scale/point validation. — `714d9aa`
  - Also ported form guard `64ec640` (`8e22319` BUG-079 — literal `"Off"` allowed in required text fields).
  - `LNX-016` complete (`5cc6ce9`, `0b5d55e`, `714d9aa`, plus `64ec640`); headless suite 473 passed; BUG-065/067/068/079/080 guards folded in; BUG-081 (atomic CSV export) deferred to MeasurementsDialog `MS-037`; CI pending push.

### FM8 — Headless CLI & Local Automation
- [x] **MS-030** **Headless CLI (`python -m app.cli`)** *(Win: `07d0c76`; guards `5a03597` BUG-071, `e62fc81` BUG-076)* — `app/cli.py` (inspect/search/split/merge/rotate/watermark/bates/sanitize/optimize/export-text/export-images/metadata + JSON)
  Zero-Qt `argparse` subcommands; format/DPI and split-range validation happen before creating output dirs; engines close in `finally`. — `7452b96`, `3b020b5`
- [x] **MS-031** **Shared Automation Tool Registry** *(Win: `56834b0`; guards `bb516ba` BUG-073, `f480dc9` BUG-074)* — `app/core/automation.py`
  `ToolSpec`/`TOOL_REGISTRY` with 10 tools (inspect, search, export-text, security, signatures, compare, sanitize, optimize, redact, ocr-detect) and required-string/int validation. — `e01e2ba`
- [x] **MS-032** **Opt-In Local MCP Server** *(Win: `237508a`; guard `7a9cc21` BUG-075)* — `app/mcp_server.py` (stdio, offline, zero telemetry)
  JSON-RPC 2.0 `initialize`/`ping`/`tools/list`/`tools/call` + envelope validation (version, id type, method). — `6cf4916`
  - `LNX-017` complete (`7452b96`, `e01e2ba`, `6cf4916`, plus `3b020b5`); headless suite 480 passed; BUG-071/073/074/075/076 guards folded in; CI pending push.

### FM9 — Dedicated GUI Dialogs & Workflow Polish
- [x] **MS-033** **Search & Redact Dialog** *(Win: `38a3f8d`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  `SearchRedactDialog` with PII regex presets (`Custom`, `Email`, `US SSN`, `Phone`, `Credit Card`), regex/case toggles, preview match count, and metadata-strip option. — `bf2a467`
- [x] **MS-034** **Compare PDFs Dialog** *(Win: `8c10845`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  `CompareDialog` with comparison picker, changed-page summary, per-page visual diff list, unified text diff viewer, and jump-to-page. — `9ece8bf`
- [x] **MS-035** **Security & Permissions Dialog** *(Win: `b83cfa2`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  `SecurityDialog` showing encryption/permission flags with password-authenticated unlock and document replacement. — `f61facf`
- [x] **MS-036** **Digital Signatures Dialog** *(Win: `4a9bb65`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  `SignaturesDialog` listing `/Sig` fields with signer, reason, coverage, and jump-to-page action. — `e667cc7`
- [x] **MS-037** **Calibrated Measurements Dialog** *(Win: `4d7b155`; guard `7f6aef9` BUG-081)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  `MeasurementsDialog` listing/removing calibrated distance/perimeter/area items with scale presets and atomic CSV export. — `0f7e93d`
- [x] **MS-038** **Export Images Dialog** *(Win: `3426665`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  `ExportImagesDialog` configuring DPI (`72`–`600`), format (`PNG`/`JPEG`), page scope (`All`/`Current`/`Custom Range`), and filename preview. — `fc2551e`
- [x] **MS-039** **Extended Headless CLI Subcommands** *(Win: `165b148`; guard `8fb4330` BUG-077)* — `app/cli.py`
  Added `compare`, `redact`, `security`, `signatures`, `unlock`, `crop`, `resize`, `impose`, and `ocr-detect`; compare prints 1-based changed pages. — `835dac1`
- [x] **MS-040** **Organizer Extract Count & Ribbon Color Helper** *(Win: `82ce495`)* — `app/ui/dialogs.py`, `app/ui/ribbon.py`
  `OrganizerDialog` `Extract Selected` count/tooltip and shared `_safe_qcolor` helper already present from base-phase ports (`4cff12d`, `43aed9c`); verified with existing tests.
  - `LNX-018` complete (`bf2a467`, `9ece8bf`, `f61facf`, `e667cc7`, `0f7e93d`, `fc2551e`, `835dac1`, plus `b2b12a7` BUG-082); BUG-077/081/082 guards folded in; CI pending push.

### FM10 — Document Auditing, Links, Images, Annotations & Export Reports
- [x] **MS-041** **Font Usage Audit (`audit_pdf_fonts`)** *(Win: `9a93b20`)* — `app/core/document_ops.py`
  Deduplicated font records with name, type, encoding, embedding status, subset flag, and page indices. — `2fedcbc`
- [x] **MS-042** **Embedded Image Extractor (`list_embedded_images`, `extract_embedded_images`)** *(Win: `dcacf81`)* — `app/core/document_ops.py`
  Lists deduplicated image XObjects and extracts raw/PNG bytes. — `653a200`
- [x] **MS-043** **Hyperlink Inspector & Manager (`list_links`, `add_link`, `remove_link`)** *(Win: `5a3c737`)* — `app/core/document_ops.py`
  Lists URI/GoTo/launch/named links, adds URI or page links, and removes by index with strict rect/page guards. — `a16f5f1`
- [x] **MS-044** **Annotation Summary Export (`export_annotations_summary`)** *(Win: `2238e0b`)* — `app/core/document_ops.py`
  Structured records plus JSON, Markdown, and RFC-4180 CSV output. — `f5318f1`
- [x] **MS-045** **Bookmark / Outline JSON & Markdown Export/Import** *(Win: `3f9e02f`)* — `app/core/document_ops.py`
  `export_toc_json`, `export_toc_markdown`, and `import_toc_json` over `set_toc_entries`. — `e45e0bb`
- [x] **MS-046** **Auto-Generate Bookmarks from Headings (`auto_generate_toc`)** *(Win: `1c03b17`)* — `app/core/document_ops.py`
  Heuristic larger-heading detector building hierarchical `[level, title, page]` entries with strict `min_ratio`/`max_levels` validation. — `2b1f0a0`
- [x] **MS-047** **Document Audit & Fonts Inspector Dialog (`DocumentAuditDialog`)** *(Win: `87936c1`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Tabbed Fonts/Images/Links auditor with image extraction to folder and jump-to-link page. — `3cb2b5a`
- [x] **MS-048** **Annotations Summary Export Dialog (`AnnotationSummaryDialog`)** *(Win: `de82945`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Annotation preview with type counts and atomic Markdown/CSV/JSON export. — `2ec6e50`
- [x] **MS-049** **Expand Automation Registry & CLI (`fonts`, `images`, `links`, `annots`, `toc-export`, `auto-toc`)** *(Win: `17d540d`)* — `app/core/automation.py`, `app/cli.py`
  Six new automation tools (`pdf_fonts`, `pdf_images`, `pdf_links`, `pdf_annots`, `pdf_toc_export`, `pdf_auto_toc`) and matching CLI subcommands. — `7be78e7`
- [x] **MS-050** **Redaction Dry-Run Counter & Bates Removal Helper** *(Win: `b72e655`)* — `app/core/document_ops.py`, `app/ui/dialogs.py`
  `list_redaction_hits` dry-run matcher reused by `SearchRedactDialog._preview_matches` and `remove_bates_numbering`. — `9d806a9`
  - `LNX-019` complete (`2fedcbc`, `653a200`, `a16f5f1`, `f5318f1`, `e45e0bb`, `2b1f0a0`, `3cb2b5a`, `2ec6e50`, `7be78e7`, `9d806a9`); full headless suite 498 passed; CI pending push.

### FM11 — Preflight, Page Labels, Scanner Interleave, Statistics & Burst
- [x] **MS-051** **Document Preflight / Health Audit (`run_pdf_preflight`)** *(Win: `c439f7e`; guard `96ea7b1` BUG-093)* — `app/core/document_ops.py`
  Structured pass/warn checks for encryption, unembedded fonts, oversized images, missing metadata, scanned pages, JavaScript actions, and empty outlines. — `10a966e`
- [x] **MS-052** **Page Labels Helpers (`get_page_labels`, `set_page_labels`)** *(Win: `f96fc59`; guard BUG-094)* — `app/core/document_ops.py`
  Read/write `/PageLabels` number trees with rule dedupe and bounds validation. — `594dc0f`
- [x] **MS-053** **Interleave / Alternate Merge (`interleave_pdfs`)** *(Win: `400da66`)* — `app/core/document_ops.py`
  Merge odd/even scanner captures with optional even-document reversal and strict bool validation. — `14c35ba`
- [x] **MS-054** **Blank Page Detection & Removal (`detect_blank_pages`, `remove_blank_pages`)** *(Win: `82af0e2`; guards BUG-096/097)* — `app/core/document_ops.py`
  Raster ink-coverage + text blank detection that skips annotation/widget pages and preserves the single-page invariant. — `1bc749d`
- [x] **MS-055** **Document Statistics (`compute_document_stats`)** *(Win: `86bdd23`)* — `app/core/document_ops.py`
  Page/word/character/line counts, reading-time estimate, annotation/image/font totals. — `129a29f`
- [x] **MS-056** **Corner / Header-Footer Text Stamp (`stamp_pages_text`)** *(Win: `813d37e`; guard `bb2de43` BUG-101)* — `app/core/document_ops.py`
  Rotation-aware corner/margin `{page}`/`{total}` text stamping for selected page ranges. — `69d1e73`
- [x] **MS-057** **Burst PDF to Single Pages (`burst_pdf_pages`)** *(Win: `d424c28`)* — `app/core/document_ops.py`
  One single-page PDF per page with zero-padded names and remapped TOC entries. — `c01f252`
  - Also folded BUG-098 `_clean_pdf_stem` path traversal stripping (`8c23e3e`) into MS-057.
- [x] **MS-058** **Document Preflight & Statistics Dialog (`PreflightDialog`)** *(Win: `fef04b8`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Pass/warn preflight checklist + stats with atomic JSON/Markdown export, wired to palette `Document Preflight & Statistics...`. — `5a37053`
- [x] **MS-059** **Interleave & Burst PDF Workflows (`InterleaveDialog`, `open_burst_pdf_dialog`)** *(Win: `c772c9e`; guard BUG-100)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Odd/even picker with reverse-even toggle, palette `Interleave Odd/Even PDFs...` / `Burst PDF to Single Pages...`, wrapped exception guard. — `dd6b8ae`
- [x] **MS-060** **Expand CLI & Automation Registry (`preflight`, `stats`, `blank-pages`, `burst`, `interleave`)** *(Win: `d4b591c`)* — `app/core/automation.py`, `app/cli.py`
  Five new CLI subcommands and automation tools (`pdf_preflight`, `pdf_stats`, `pdf_blank_pages`, `pdf_burst`, `pdf_interleave`). — `c4b3d51`
  - Also fixed BUG-083 `52e5040`, BUG-084/085/088-092 `2c2fa5b`, BUG-086/087 `c301529`, BUG-099 `96f46a2`, BUG-102 `9044cba`, and restored SignaturesDialog jump test `2e4f9b0`.
  - `LNX-020` complete (`10a966e`, `594dc0f`, `8c23e3e`, `96ea7b1`, `14c35ba`, `1bc749d`, `129a29f`, `69d1e73`, `bb2de43`, `c01f252`, `52e5040`, `2c2fa5b`, `c301529`, `96f46a2`, `5a37053`, `9044cba`, `dd6b8ae`, `c4b3d51`, `2e4f9b0`); CI pending push.

### FM12 — Grayscale, Flatten, Page Utilities, Images ZIP & New Dialogs
- [x] **MS-061** **Convert PDF to Grayscale (`convert_pdf_grayscale`)** *(Win: `49ce664`; guards BUG-107/112 in `001ca72`)* — `app/core/document_ops.py`
  DPI-bounded grayscale raster assembly preserving page sizes and Info metadata. — `5d92dfc`
- [x] **MS-062** **Reverse Page Order (`reverse_pdf_pages`)** *(Win: `4e0a8ee`)* — `app/core/document_ops.py`
  Reverses all pages while remapping outlines/Bates numbering via `organize_pages`. — `fc39c7b`
- [x] **MS-063** **Flatten All Annotations & Forms (`flatten_pdf_all`)** *(Win: `06b5be7`)* — `app/core/document_ops.py`
  Bakes widgets and annotations permanently via `doc.bake(annots=True, widgets=True)`. — `1e835ae`
- [x] **MS-064** **Extract Page Subset (`extract_pdf_pages`)** *(Win: `a36d633`)* — `app/core/document_ops.py`
  Extracts specific 0-based page indices with strict range validation. — `2571f8f`
- [x] **MS-065** **Duplicate Pages (`duplicate_pdf_pages`)** *(Win: `816d161`; guards BUG-108/109 in `001ca72`)* — `app/core/document_ops.py`
  In-place page duplication validated for list input and in-range indices. — `d7661e3`
- [x] **MS-066** **Insert Blank Pages (`insert_blank_pages`)** *(Win: `243ab5c`)* — `app/core/document_ops.py`
  Inserts blank pages at any position matching neighbor dimensions. — `c723ea1`
- [x] **MS-067** **Export Embedded Images as ZIP (`export_images_zip`)** *(Win: `7a7d3ab`)* — `app/core/document_ops.py`
  Bundles deduplicated extracted images into an in-memory ZIP archive. — `9ef7625`
- [x] **MS-068** **Page Labels Editor Dialog (`PageLabelsDialog`)** *(Win: `de77f0e`; guard `b6fd264` BUG-110)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Inspect/edit `/PageLabels` rules with preview and preservation of earlier rules. — `8667fcb`
- [x] **MS-069** **Corner Stamp & Blank-Page Cleanup UI (`CornerStampDialog`, `remove_blank_pages_action`)** *(Win: `9f9a3c1`; guard BUG-111)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  `{page}`/`{total}` corner stamper with invalid-hex guard plus palette `Remove Blank Pages` action. — `1428e23`
- [x] **MS-070** **Expand CLI & Automation Registry (`grayscale`, `reverse`, `flatten`, `remove-blanks`, `stamp`, `images-zip`)** *(Win: `cfa79e1`)* — `app/core/automation.py`, `app/cli.py`
  Six CLI subcommands and automation tools (`pdf_grayscale`, `pdf_reverse`, `pdf_flatten`, `pdf_remove_blanks`, `pdf_stamp`, `pdf_images_zip`). — `c7b0a78`
  - Also fixed BUG-103..106 `eef234c` and BUG-107..109/112 `001ca72`.
  - `LNX-021` complete (`5d92dfc`, `fc39c7b`, `1e835ae`, `2571f8f`, `d7661e3`, `c723ea1`, `9ef7625`, `8667fcb`, `b6fd264`, `1428e23`, `c7b0a78`, `eef234c`, `001ca72`); CI pending push.

### FM13 — Page Label Rules, Margins, Markdown Export, Integrity & Metadata Scrub
- [x] **MS-071** **Read Raw Page Label Rules (`get_page_label_rules`)** *(Win: `cd7bc9a`)* — `app/core/document_ops.py`
  Sorted raw `/PageLabels` rule dicts for editors. — `8667fcb`
- [x] **MS-072** **Export PDF Text as Markdown (`export_text_markdown`)** *(Win: `64b09cb`)* — `app/core/document_ops.py`
  Healed text grouped into `## Page <label>` Markdown sections. — `abd5867`
- [x] **MS-073** **Add Page Padding Margins (`add_page_margins`)** *(Win: `9f7bc28`)* — `app/core/document_ops.py`
  Vector padding via `show_pdf_page` with safe margin handling and metadata preservation. — `0063d60`
- [x] **MS-074** **Strip Metadata & XMP Stream (`strip_pdf_metadata`)** *(Win: `8234ec0`)* — `app/core/document_ops.py`
  Clears Info dictionary and XML/XMP metadata with GC rewrite. — `cbda980`
- [x] **MS-075** **Text Annotations JSON Import (`import_text_annotations_json`)** *(Win: `8e81965`)* — `app/core/document_ops.py`
  Re-imports sticky-note annotations from exported JSON summaries with coordinate validation. — `c8e8aa3`
- [x] **MS-076** **Verify PDF Integrity (`verify_pdf_integrity`)** *(Win: `2bcb85c`)* — `app/core/document_ops.py`
  Structured `{ok, page_count, xref_count, is_encrypted, errors}` catalog/page-tree/xref report. — `9b5de04`
- [x] **MS-077** **Extract Pages Dialog (`ExtractPagesDialog`)** *(Win: `25462b5`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Range picker with live page-count preview opening extracted subset in a new tab. — `1b2e5c7`
- [x] **MS-078** **Add Page Margins Dialog (`AddMarginsDialog`)** *(Win: `cda5893`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Padding controls for all pages via Command Palette. — `1b2e5c7`
- [x] **MS-079** **Verify Integrity & Strip Metadata UI Actions** *(Win: `6851c71`)* — `app/ui/main_window.py`
  Palette `Verify PDF Integrity` report and `Strip Metadata & XMP` action. — `1b2e5c7`
- [x] **MS-080** **Expand CLI & Automation Registry (`verify`, `margins`, `strip-meta`, `export-md`, `label-rules`)** *(Win: `c986d56`)* — `app/core/automation.py`, `app/cli.py`
  Five CLI subcommands and automation tools (`pdf_verify`, `pdf_margins`, `pdf_strip_meta`, `pdf_export_md`, `pdf_label_rules`). — `5b88ca7`
  - `LNX-022` complete (`8667fcb`, `abd5867`, `0063d60`, `cbda980`, `c8e8aa3`, `9b5de04`, `1b2e5c7`, `5b88ca7`); full headless suite 543 passed; CI pending push.


---

## Phase 4 — Upstream M14–M16 Ports (`MS-081`..`MS-110`)

Synced from `personal-pdf-windows` @ `4242d8f`. All features and guards below are ported to Linux.

### FM14 — Page Geometry Report, Keyword Analysis, Cleanup Helpers & Selective Split
- [x] **MS-081** **Per-Page Geometry Report (`get_page_dimensions_report`)** *(Win: `3b21978`; guard BUG-130)* — `app/core/document_ops.py`
  Width/height (pt/in/mm), orientation, rotation, and label per page. — `4289087`
- [x] **MS-082** **Strip Links (`strip_pdf_links`)** *(Win: `8dc4a1f`; guard BUG-131)* — `app/core/document_ops.py`
  Removes external URI links or all links; returns `(bytes, removed)`. — `4289087`
- [x] **MS-083** **Strip Annotations (`strip_pdf_annotations`)** *(Win: `be0d3e7`)* — `app/core/document_ops.py`
  Removes non-widget annotations, keeping form widgets intact. — `c50b44f`
- [x] **MS-084** **Strip Bookmarks / Outline (`strip_pdf_outline`)** *(Win: `293c3e2`)* — `app/core/document_ops.py`
  Clears the outline tree and returns `(bytes, removed)`. — `5012eb5`
- [x] **MS-085** **Top Keywords / Word Frequency (`compute_keyword_counts`)** *(Win: `f1f10ec`)* — `app/core/document_ops.py`
  Top-N healed-text words with stop-word exclusion and length bounds. — `ce47001`
- [x] **MS-086** **Find Pages Matching Text/Regex (`find_pages_matching`)** *(Win: `6ca0b4e`)* — `app/core/document_ops.py`
  Returns 0-based page indices matching plain or regex text. — `9585afa`
- [x] **MS-087** **Page Dimensions & Keywords Dialog (`PageInfoDialog`)** *(Win: `bff6682`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Tabbed pages/keywords dialog with JSON export; palette action wired. — `6195265`
- [x] **MS-088** **Quick Cleanup UI Actions** *(Win: `f37183a`)* — `app/ui/main_window.py`
  Palette `Strip External Links`, `Strip All Annotations`, `Strip Bookmarks / Outline`. — `9b52337`
- [x] **MS-089** **Split PDF by Matching Keyword (`split_pdf_by_keyword`)** *(Win: `17c35c1`)* — `app/core/document_ops.py`
  Partitions matched vs other pages into separate buffers. — `1e950eb`
- [x] **MS-090** **Expand CLI & Automation Registry (`page-info`, `keywords`, `find-pages`, `strip-links`, `strip-annots`, `strip-toc`)** *(Win: `0522833`)* — `app/core/automation.py`, `app/cli.py`
  Six CLI subcommands and automation tools. — `475cfe0`

### FM15 — Fingerprints, Redaction Verification, Outline/DPI Audit & Preflight Metadata
- [x] **MS-091** **PDF Fingerprint Helper (`compute_pdf_fingerprint`)** *(Win: `cced2ce`)* — `app/core/document_ops.py`
  SHA-256, byte size, header version, page count, trailer `/ID` presence. — `47899a0`
- [x] **MS-092** **Redaction Verification Audit (`verify_redactions_absent`)** *(Win: `1fbc91a`; guard BUG-140)* — `app/core/document_ops.py`
  Verifies sensitive patterns absent from healed text and metadata. — `82ccfe5`
- [x] **MS-093** **Bookmark / Outline Integrity Check (`audit_pdf_outline`)** *(Win: `9ded9c5`; guard BUG-140)* — `app/core/document_ops.py`
  Count, depth, empty titles, invalid pages, hierarchy jumps, healthy flag. — `d2c0920`
- [x] **MS-094** **Image Effective DPI Audit (`audit_image_dpis`)** *(Win: `e3ed99a`)* — `app/core/document_ops.py`
  Effective rendered DPI per placed image with low/ok/high status band. — `cba363a`
- [x] **MS-095** **Extract Text by Page Range (`export_page_range_text`)** *(Win: `f18348c`; guard BUG-140)* — `app/core/document_ops.py`
  Healed text for validated 1-based page ranges. — `44f2a36`
- [x] **MS-096** **PDF Header Version Reader (`get_pdf_version`)** *(Win: `8ac04a0`)* — `app/core/document_ops.py`
  Safe `%PDF-x.y` header parse. — `b920b56`
- [x] **MS-097** **Text Annotations Extractor (`list_text_annotations`)** *(Win: `d9141fe`; guard BUG-140)* — `app/core/document_ops.py`
  Structured sticky-note annotation dicts with author/content/rect. — `637d5b1`
- [x] **MS-098** **Fingerprint & Version in `PreflightDialog`** *(Win: `978e0c7`)* — `app/ui/dialogs.py`
  Displays PDF version and SHA-256 fingerprint in dialog and reports. — `1f034a7`
- [x] **MS-099** **Strict MCP Client Compatibility (`resources/list`, `prompts/list`)** *(Win: `3bdb748`)* — `app/mcp_server.py`
  Empty `resources`/`prompts` manifest replies. — `f121be7`
- [x] **MS-100** **Expand CLI & Automation Registry (`fingerprint`, `verify-redact`, `audit-outline`, `image-dpis`, `range-text`)** *(Win: `3a4bbeb`)* — `app/core/automation.py`, `app/cli.py`
  Five CLI subcommands and automation tools. — `151a2c4`

### FM16 — Table/Link/Metadata Export, Range Rotate/Delete & Quick Summary
- [x] **MS-101** **Table CSV Export (`export_page_tables_csv`)** *(Win: `f65adf5`)* — `app/core/document_ops.py`
  PyMuPDF `find_tables()` extraction to RFC-4180 CSV. — `62b3dee`
- [x] **MS-102** **Metadata JSON Export / Import (`export_metadata_json`, `import_metadata_json`)** *(Win: `d23a373`)* — `app/core/document_ops.py`
  Classic metadata JSON round-trip. — `b04804b`
- [x] **MS-103** **Rotate Pages by Range (`rotate_pages_by_range`)** *(Win: `0c16a7a`)* — `app/core/document_ops.py`
  Range rotation by multiples of 90° preserving metadata/TOC. — `6f2491b`
- [x] **MS-104** **Single-Open Quick Summary (`summarize_pdf_quick`)** *(Win: `9591867`)* — `app/core/document_ops.py`
  One-open pages/version/size/metadata/counts summary. — `c09ba0d`
- [x] **MS-105** **Title From Filename Helper (`title_from_filename`)** *(Win: `61e9a57`)* — `app/core/document_ops.py`
  Readable title from sanitized PDF filename stem. — `c756559`
- [x] **MS-106** **Export Hyperlinks Report (`export_links_report`)** *(Win: `cb4d4a8`)* — `app/core/document_ops.py`
  External/GoTo links to JSON, Markdown, or CSV. — `7b3a6c7`
- [x] **MS-107** **Delete Pages by Range (`delete_pages_by_range`)** *(Win: `9e51631`)* — `app/core/document_ops.py`
  Range deletion enforcing the single-page invariant. — `4322775`
- [x] **MS-108** **Range Rotate / Delete / Links Report UI Actions** *(Win: `3daf7a6`)* — `app/ui/main_window.py`
  Palette actions for range rotate, range delete, and links export. — `24331f1`
- [x] **MS-109** **Metadata JSON & Tables CSV Export UI Actions** *(Win: `9324525`)* — `app/ui/main_window.py`
  Palette actions for metadata JSON and tables CSV export. — `c370412`
- [x] **MS-110** **Expand CLI & Automation Registry (`summary`, `rotate-range`, `delete-range`, `export-links`, `tables-csv`, `meta-export`)** *(Win: `6c5fc72`)* — `app/core/automation.py`, `app/cli.py`
  Six CLI subcommands and automation tools. — `08af543`


---

## Phase 5 — Upstream M17–M18 Ports (`MS-111`..`MS-130`, synced from `9aa1486`)

### FM17 — Forms Audits, Page Size Normalization, Balanced Split & Full Audit Reports
- [x] **MS-111** **Form Field Audit Summary (`audit_form_fields`)** *(Win: `688178e`)* — `app/core/document_ops.py`
  By-type counts, required/read-only totals, and missing required field names. — `4143a5d`
- [x] **MS-112** **Form Summary CSV (`export_form_summary_csv`)** *(Win: `de95dc3`)* — `app/core/document_ops.py`
  RFC-4180 CSV of page, name, type, required, read-only, value, and tooltip. — `68a90af`
- [x] **MS-113** **Orientation-Aware Page Size Normalization (`normalize_page_sizes`)** *(Win: `87761f9`)* — `app/core/document_ops.py`
  Scales all pages to a preset while preserving landscape/portrait, metadata, and TOC. — `7e3500b`
- [x] **MS-114** **Balanced Split Into N Parts (`split_pdf_into_n_parts`)** *(Win: `537b873`)* — `app/core/document_ops.py`
  Near-equal contiguous chunks with remapped TOC entries. — `9ffe39a`
- [x] **MS-115** **Blank Cleanup + Optimize Pipeline (`cleanup_and_optimize_pdf`)** *(Win: `a1d260f`)* — `app/core/document_ops.py`
  Removes blank pages (single-page invariant) then optimizes, returning size stats. — `516bd3b`
- [x] **MS-116** **Nested HTML Outline Export (`export_toc_html`)** *(Win: `c29aeff`)* — `app/core/document_ops.py`
  HTML-escaped nested `<ul><li>` outline with page anchors. — `c77f6c8`
- [x] **MS-117** **Full Combined Audit Report (`export_full_audit_report`)** *(Win: `b761a05`)* — `app/core/document_ops.py`
  Summary, fingerprint, preflight, outline, forms, and top keywords as JSON or Markdown. — `b52cafa`
- [x] **MS-118** **Form Audit / Full Audit / Cleanup Optimize UI Actions** *(Win: `c5e0140`)* — `app/ui/main_window.py`
  Palette actions for form audit, full audit report export, and cleanup+optimize. — `4e39453`
- [x] **MS-119** **Split Into N Parts & Normalize Page Sizes UI Actions** *(Win: `7da8d04`)* — `app/ui/main_window.py`
  Palette actions for balanced N-part split and orientation-matched normalize sizes. — `ae4d592`
- [x] **MS-120** **Expand CLI & Automation Registry (`audit-forms`, `forms-csv`, `normalize-sizes`, `split-parts`, `full-audit`, `toc-html`)** *(Win: `a681638`)* — `app/core/automation.py`, `app/cli.py`
  Six CLI subcommands and automation tools. — `20efd21`

### FM18 — Text Diff, Outline Repair, Image-to-PDF, Contact Sheets & Export Pipelines
- [x] **MS-121** **Unified PDF Text Diff (`diff_pdf_text`)** *(Win: `2e96596`)* — `app/core/document_ops.py`
  Unified line diff with added/removed counts and identical flag. — `984168d`
- [x] **MS-122** **Outline Hierarchy Repair (`normalize_outline_hierarchy`)** *(Win: `461e458`)* — `app/core/document_ops.py`
  Fixes level jumps, clamps page targets, normalizes whitespace, drops blanks. — `883b4c5`
- [x] **MS-123** **Images to PDF Converter (`images_to_pdf`)** *(Win: `6ec0d05`)* — `app/core/document_ops.py`
  Assembles PNG/JPEG buffers into a multi-page PDF with optional preset/margin. — `37fdc99`
- [x] **MS-124** **Contact Sheet PDF Generator (`build_contact_sheet_pdf`)** *(Win: `86d555c`)* — `app/core/document_ops.py`
  Thumbnail grid with page labels and sheet pagination. — `bef744b`
- [x] **MS-125** **Per-Page JSONL Exporter (`export_pages_jsonl`)** *(Win: `af42413`)* — `app/core/document_ops.py`
  Emits `{page, label, char_count, word_count, text}` per line. — `2018451`
- [x] **MS-126** **Selective Metadata Redaction (`redact_metadata_fields`)** *(Win: `f88fc1f`)* — `app/core/document_ops.py`
  Clears/replaces chosen classic metadata keys while preserving others. — `dacd23c`
- [x] **MS-127** **Page Color / Grayscale / Blank Classifier (`classify_page_colors`)** *(Win: `581f049`)* — `app/core/document_ops.py`
  Low-DPI thumbnail sampling to classify each page. — `045cc32`
- [x] **MS-128** **Text Diff / Contact Sheet / Color Classify UI Actions** *(Win: `10db4fe`)* — `app/ui/main_window.py`
  Palette actions for text diff export, contact sheet generation, and color classification. — `3d803b1`
- [x] **MS-129** **Normalize Bookmarks & Export Pages JSONL UI Actions** *(Win: `7ce1839`)* — `app/ui/main_window.py`
  Palette actions for outline normalization and JSONL export. — `5b8e00e`
- [x] **MS-130** **Expand CLI & Automation Registry (`text-diff`, `normalize-toc`, `images-to-pdf`, `contact-sheet`, `pages-jsonl`, `classify-colors`)** *(Win: `05545d0`)* — `app/core/automation.py`, `app/cli.py`
  Six CLI subcommands and automation tools. — `84ff573`

> **Out of Scope:** Cloud accounts, telemetry/analytics, online e-sign servers, cloud-only AI, and WebAssembly/browser ports.

---

## Module & Packaging Parity Snapshot

| Area | Windows Edition (`71cd250`) | Linux Edition |
| --- | --- | --- |
| `app/core/*` (`models`, `ligatures`, `fonts`, `signature`, `document_ops`, `platform_paths`, `automation`) | Registry fonts, Win paths | **Ported** (`fontconfig`, XDG paths) + `MS-007`/`008`/`010`/`014`–`031`/`041`–`046`/`050`–`080`/`111`–`117`/`121`–`127` (`LNX-011`–`LNX-022`) |
| `app/core/pdf_engine.py` | Full + `MS-004`/`006`/`009`/`013` | **Ported** (`MS-004`, `MS-006`–`MS-009`, `MS-013`; `LNX-010`–`LNX-017`) |
| `app/ui/*` (`theme`, `icons`, `floating_bar`, `text_editor`, `sidebar`, `ribbon`, `page_widget`, `main_window`, `dialogs`) | Complete + `MS-001`..`MS-130` | **Base Phase + `MS-001`..`MS-130` Ported** (`LNX-005`..`LNX-022` + Phase 4 `MS-081`..`MS-110` + Phase 5 `MS-111`..`MS-130`) |
| Headless (`app/cli.py`, `app/core/automation.py`, `app/mcp_server.py`) | `MS-030`..`MS-032` + `MS-039` + `MS-049` + `MS-060`/`070`/`080`/`090`/`099`/`100`/`110`/`120`/`130` | **Ported** (`MS-030`..`MS-032`, `MS-039`, `MS-049`, `MS-060`, `MS-070`, `MS-080`, `MS-090`, `MS-099`, `MS-100`, `MS-110`, `MS-120`, `MS-130`; `LNX-017`–`LNX-022` + Phases 4–5) |
| Build & Artifacts | `windows-latest` / `.exe` | `archlinux:latest` / **Both `.AppImage` + `PKGBUILD`** |
| Printing & Links | Qt6 `QPrinter` + `OleInitialize` | Qt6 `QPrinter` + CUPS + Save as PDF (`xdg-open`) |
| Settings Storage | Windows Registry (`QSettings`) | `~/.config/Personal/Personal PDF Suite.conf` (XDG) |

---

## Bugs Tracker

### Open Bugs
- None currently queued.

### Linux-Specific Bugs Fixed
- [x] **LNX-BUG-001** `app/core/fonts.py` (`_discover_fontconfig_fonts`): Added `discover_font_families(allow_fontconfig=False)` test override and complete font cache invalidation (including `get_font_archive` and `build_mupdf_font_css`); CI tests verify directory/catalog fallback when `fc-list` is absent, fails, or returns malformed lines. — `e7b5a09`
- [x] **LNX-BUG-002** `app/core/signature.py` (`render_typed_signature_png`): Prefer Regular/Bold/Italic faces during fontconfig discovery and added Noto Serif / DejaVu italic & bold-italic fallbacks so cursive/italic signatures render correctly under minimal Arch installs (`noto-fonts` / `ttf-dejavu` only). — `3aab932`, `721372c`

### Upstream Windows Bugs Ported in Phase 1 (`LNX-005`..`LNX-008`)
- **M3 (`LNX-005`–`LNX-007`):** `3b11134`, `83744ec`, `8bbcf5c` (`BUG-027`), `c32ee93` (`BUG-040`), `73be7d4` (`BUG-041`), `7ed29e4` (`BUG-042`), `8c1e46a`, `e650b26`, `2070639` (`BUG-010`), `6d3a17d` (`BUG-013`), `d8cd99e` (`BUG-011`).
- **M4 (`LNX-008`):** `e3f6b82` (`BUG-039`), `88e945a` (`BUG-033`), `421f956` (`BUG-028`), `8ec69b4` (`BUG-025`), `389aa2c` (`BUG-037`), `f9886f1` (`BUG-007`), `046bd7b` (`BUG-001`), `2548a59` (`BUG-006`), `1acb517` (`BUG-009`), `629cd21` (`WIN-BUG-043`), `2c63f33` (invalid color fallback).

### Already Ported / Prevented Upstream Bugs
- `6c232d9` (`88cf233` `BUG-047`) — `dialogs.py` (`CommandPaletteDialog._populate` guards non-string queries)
- `0777d00` (`BUG-044`, `BUG-045`, `BUG-048`) — `document_ops.py` (attachment filename/data/name/size guards in `add_attachment`, `extract_attachment`, `remove_attachment`, `list_attachments`)
- `2cf4666` (`BUG-046`) — `document_ops.py` (`optimize_pdf` strict numeric guards via `_safe_bates_int`; MuPDF `dpi_threshold > dpi_target` Linux fix)
- `8ccb64c` (`2c22400` `BUG-049`) — `dialogs.py` (`StickyNoteDialog.__init__` guards non-string text/html/author/color args)
- `f162a77` (`aa70755` `BUG-053`) — `pdf_engine.py` (persists and restores `StickyNote.status` and `replies` via annotation metadata across save/reopen)
- `afc93af` (`53883e1` `BUG-054`, `39900bb` `BUG-057`, `dd3e828` `BUG-062`) — `document_ops.py`/`dialogs.py` (page box rect finite guard, `get_page_boxes` page_idx guard, `PageBoxesDialog` page arg guard)
- `1c425fb` (`5f0fbf0` `BUG-058`) — `document_ops.py` (`impose_pages` rejects non-string mode)
- `fc3274a` (`56abee1` `BUG-059`) — `document_ops.py` (`resize_pages` guards non-numeric/non-finite dimensions)
- `710c3ba` (`447735a` `BUG-061`) — `dialogs.py` (`CropPagesDialog` guards invalid total/current page args)
- `4d1b24e` (`ba39b33` `BUG-056`, `18c4203` `BUG-060`) — `document_ops.py` (`import_form_data` rejects non-bytes data; FDF strings escape/unescape CR/LF)
- `3710807` (`4c9a0d6` `BUG-055`) — `document_ops.py` (`update_form_field_properties` guards page_idx and non-finite max_len)
- `de00894` (`c8d9f68` `BUG-063`) — `document_ops.py` (`add_form_field` validates finite rect coords and minimum size)
- `a130240` (`e4d3d8a` `BUG-069`) — `document_ops.py` (`reset_form_fields` preserves signature widgets/signatures)
- `4cd39e9` (`39914d9` `BUG-064`, `7535041` `BUG-070`) — `document_ops.py` (`inspect_security` reads raw `/Encrypt /P`; `unlock_pdf` allows unencrypted PDFs with empty/None password)
- `58e79cf` (`e5dddd9` `BUG-066`) — `document_ops.py` (`search_and_redact_pdf` regex matches multi-word patterns across full lines)
- `f224b7b` (`f3a763e` `BUG-072`, `a79cd21` `BUG-078`) — `document_ops.py` (`inspect_digital_signatures` supports inline `/V` dict and validates ByteRange start/monotonicity)
- `5cc6ce9` (`3e8dc9d` `BUG-067`) — `document_ops.py` (`compare_pdfs` validates byte inputs and closes `doc_a` if opening `doc_b` fails)
- `714d9aa` (`f59f2fe` `BUG-065`, `8e22319` `BUG-080`) — `document_ops.py` (measurement scale/point strict finite validation)
- `0b5d55e` (`4982015` `BUG-068`) — `document_ops.py` (`ocr_pdf_tesseract` reuses open document instead of reopening)
- `64ec640` (`8e22319` `BUG-079`) — `document_ops.py` (required-field validation allows literal `"Off"` text in non-toggle fields)
- `7452b96` (`5a03597` `BUG-071`) — `app/cli.py` (`export-images` validates format/DPI before creating `out_dir`)
- `3b020b5` (`e62fc81` `BUG-076`) — `app/cli.py` (`split` validates page ranges before creating `out_dir`)
- `e01e2ba` (`bb516ba` `BUG-073`, `f480dc9` `BUG-074`) — `app/core/automation.py` (required-string/int validation; `PDFDocumentEngine.close()` in search)
- `6cf4916` (`7a9cc21` `BUG-075`) — `app/mcp_server.py` (rejects non-2.0 `jsonrpc`, invalid `id` types, and empty/missing `method`)
- `7452b96` / `3b020b5` / `835dac1` (`8fb4330` `BUG-077`) — `app/cli.py` (`search`/`rotate`/`export-images` close engines in `finally`; CLI `compare` prints 1-based changed pages)
- `0f7e93d` (`7f6aef9` `BUG-081`) — `dialogs.py` (`MeasurementsDialog` exports CSV atomically via `write_bytes_atomic`)
- `b2b12a7` (`4e65cdf` `BUG-082`) — `main_window.py` (removed unused dialog-moved imports: `compare_pdfs`, `inspect_digital_signatures`, `inspect_security`, `search_and_redact_pdf`)
- `fb240a5` (`WIN-BUG-043`), `43aed9c` (`FEAT-040`), `2c63f33` — `dialogs.py`/`ribbon.py` (SplitDialog `total_pages` guard, shared safe-color helper, font alias selection)
- `ed85022` (`BUG-038`), `ba70058` — `ligatures.py` (non-string guard & preserve `?`)
- `6969511` (`BUG-030`), `c875536` (`BUG-026`) — `signature.py` (non-string & threshold guards)
- `a7349be` (`BUG-029`), `5ab98dd` (`BUG-032`), `2d73139` (`BUG-019`), `a548db8` (`BUG-018`), `13dbae4` (`BUG-031`), `8ddfe47` (`BUG-021`), `b02fb4e` (`BUG-020`), `aeeb497` (`BUG-022`), `39c6e21` (`BUG-012`), `05730aa` (`BUG-015`), `ee7e32b` (`BUG-016`), `0820553` (`BUG-035`), `bd76f6b` (`BUG-017`), `bd7fa83` (`BUG-034`), `c69f24f` (`BUG-024`), `d38a217`, `b5d9934` (`BUG-036`), `863fff9` (`BUG-014`), `fc5370d` (`BUG-004`) — `document_ops.py`
- `52e5040` (`d304764` `BUG-083`) — `document_ops.py` (`add_link` URI exclusivity and positive rect guards)
- `2c2fa5b` (`4261cbd` `BUG-084,085,088,090,091,092`, `9725b35` BUG-089) — `document_ops.py`/`automation.py` (TOC export/import, image extraction try/except, measurement CSV bool guard, markdown whitespace, format arg validation, redaction hits snippet)
- `c301529` (`ae03b7f` `BUG-086, BUG-087`) — `dialogs.py` (`DocumentAuditDialog` jump tab guard/image ellipsis/OSError, `AnnotationSummaryDialog` filters + OSError)
- `96f46a2` (`a59af11` `BUG-099`) — `automation.py` (optional bool/int schema arg validation)
- `9044cba` (`36abe7e` `BUG-102`) — `dialogs.py` (`MeasurementsDialog._refresh` guards invalid scale/page_idx)
- `96ea7b1` (`b7e4f74` `BUG-093`) — `document_ops.py` (tightened preflight JavaScript-action regex)
- `594dc0f` (`f96fc59` `BUG-094`) — `document_ops.py` (`set_page_labels` dedupe + bounds validation)
- `1bc749d` (`82af0e2` `BUG-096/097`) — `document_ops.py` (blank-check threshold bounds, skip annot/widget pages, single-page invariant)
- `8c23e3e` (`b7e4f74` `BUG-098`) — `document_ops.py` (`_clean_pdf_stem` strips path traversal via `os.path.basename`)
- `bb2de43` (`b7e4f74` `BUG-101`) — `document_ops.py` (rotation-aware `stamp_pages_text` placement)
- `dd6b8ae` (`5be6e3b` `BUG-100`) — `main_window.py`/`dialogs.py` (burst PDF action catches exceptions)
- `eef234c` (`310b0e9`/`06f1726` `BUG-103..106`) — `signature.py`/`fonts.py` (empty bytes, non-string style/font args/HTML guards)
- `001ca72` (`5d10732` `BUG-107..109,112`) — `document_ops.py` (`convert_pdf_grayscale` non-empty bytes + metadata preservation; `duplicate_pdf_pages` list/tuple and index validation)
- `8667fcb`/`b6fd264` (`53d28cc` `BUG-110`) — `dialogs.py` (`PageLabelsDialog` preserves earlier rules)
- `1428e23` (`02d3f58` `BUG-111`) — `dialogs.py` (`CornerStampDialog` rejects invalid hex color)
- `80f19f2`, `b11cc4b` — `pdf_engine.py` (TOC bounds clamping & empty-dict prune)
- `5eba83f` (`24a7a75` `BUG-113..116,120..122`, `685cb1e` `BUG-117`, `410d0a3` `BUG-118, BUG-119`) — `document_ops.py`/`models.py`/`sidebar.py` (metadata/TOC preservation, bool/non-string arg guards, `StickyNote.pos` finite check, sidebar bool indices & locked `note_reply`)
- `3e1b3ba` (`1faae9a`/`fe4067e` `BUG-123`, `d8d4456` `BUG-124`, `3677d9a` `BUG-125, BUG-126`, `344beac` `BUG-127..129,132`, `fbb43d4` `BUG-133..139`) — `icons.py`/`theme.py`/`floating_bar.py`/`text_editor.py`/`ribbon.py` (icon cache normalization + size cap, accent hex validation, invalid color/align/size/zoom guards, ribbon safe QColor & non-string/bool/NaN guards)
- `0fff975` (`72f200d` `BUG-143`) — `page_widget.py` (`_qcolor` guards non-string hex and non-finite/bool alpha)
- `764c3f0` (`b80ebcd` `BUG-051`, `790c8fb` `BUG-052`) — `document_ops.py` (`normalize_bates_config` guards non-dict input; `update_metadata` returns input unchanged for non-dict meta)
- `599129d` (`ba8388e` `BUG-144..152`) — `document_ops.py` (Bates position whitelist + string-only fields, `_pdf_ascii_string_literal` via `_escape_pdf_str`, OCG regex whitespace fix, image list/extract bytes validation, bool-safe link `target_page`, table-cell whitespace collapse, scalar-only metadata JSON import, no-op 360° range rotate, links report whitespace collapse)
- `b135bb2` (`69a29d6` `BUG-153..157`) — `mcp_server.py`/`document_ops.py` (non-finite float JSON-RPC id, whitespace-only method, bad regex → `ValueError`, validated/precompiled redaction patterns, bool outline level/page invalid)
- `ccd10c8` (`a1dd073` `BUG-158..162`) — `document_ops.py` (non-empty bytes validation and immutable `bytes` no-op returns in `strip_pdf_links`/`strip_pdf_annotations`/`strip_pdf_outline`/`import_text_annotations_json`/`add_page_margins`)
- `4289087` (`a4c1705` `BUG-130, BUG-131`) — `document_ops.py` (`get_page_dimensions_report`/`strip_pdf_links` non-empty bytes validation)
- `82ccfe5`, `d2c0920`, `44f2a36`, `637d5b1` (`89876c9` `BUG-140..142`) — `document_ops.py` (non-empty bytes checks and outline hierarchy jump counting)

## Phase 6: Headless CLI & Automation Completeness (`LNX-023`..`LNX-025`)
- [x] **LNX-023** Headless CLI subcommands + automation tools for page-level operations (`extract-pages`, `duplicate-pages`, `insert-blank`, `page-boxes`, `set-page-box`, `page-labels`, `set-page-labels`) — `8d9e114`
- [x] **LNX-024** Headless CLI subcommands + automation tools for form data & authoring (`form-export`, `form-import`, `form-fields`, `add-form-field`, `reset-forms`, `missing-required`) — `ba27014`
- [x] **LNX-025** Headless CLI subcommands + automation tools for attachments, annotations, and link management (`list-attachments`, `extract-attachment`, `add-attachment`, `remove-attachment`, `list-annotations`, `import-annotations`, `add-link`, `remove-link`) — `6d04f72`
- BUG-050 fixed (`53d3a48`): `BatesDialog.__init__` ignores non-dict config safely.

## Linux-Originated Fixes (UI Usability & Bug Reports)
- `e6939e9` (`BUG-163`) — `app/ui/page_widget.py`: `_store_for_overlay_item` falls back to searching all pages so erased annotations on multi-page documents stay consistent with the Notes/Annotations sidebar.
- `3df98ef` (`FEAT-042`) — `app/ui/icons.py`: added modern vector SVG icons (`arrow_left`, `arrow_right`, `arrow_up`, `arrow_down`, `scroll_bar`, `close`).
- `a8e5a12` (`BUG-164`) — `app/ui/sidebar.py`: prevent re-entrant `_render_visible_thumbnails` calls during `refresh_thumbnails()` list rebuild (Qt scrollbar `valueChanged` fired while clearing the list), fixing missing thumbnails for pages reordered via Organizer / page move. Regression test in `tests/test_gui_app.py` (`test_sidebar_thumbnails_refresh_after_organizer_page_reorder`).
- `a548bfb` (`BUG-165`) — `app/ui/icons.py`: removed six duplicate `_SVGS` registry entries (`chevron_left`, `chevron_right`, `up`, `down`, `page_up`, `page_down`) left behind by FEAT-042, so the icon dict has no shadowed keys.
- `cb56626` (`FEAT-043`) — `app/ui/dialogs.py`, `app/ui/ribbon.py`: replaced Unicode arrow/close glyphs in `OrganizerDialog`, `MergeDialog`, `OutlineEditorDialog`, `PdfPrintDialog` and the `SelectionPropertiesBar` close button with theme-aware vector icons (`make_icon`), plus dark/light icon refresh for the selection bar. Regression test `test_dialog_and_selection_buttons_use_vector_icons_not_glyphs` in `tests/test_gui_app.py`.
- `d20614b` (`FEAT-044`) — `app/ui/theme.py`: added modern slim rounded `QScrollBar` styling (vertical & horizontal, hover handle states, no arrow buttons, theme-matched track/corner colors) in both light and dark modes, replacing Qt's default platform scrollbars. Tests in `tests/test_ui_theme_icons.py` assert the selectors and light/dark handle colors.

## M19–M22 Upstream Ports (`MS-131`..`MS-170`, synced from `909e677`)
- [x] **MS-131**..**MS-137** Core document engine features (`export_links_html`, `find_duplicate_pages`, `extract_page_text`, `count_matches_per_page`, `remove_duplicate_pages`, `export_summary_markdown`, `apply_branding_bundle`) with strict safety guards (`BUG-163`..`172`).
- [x] **MS-138**..**MS-140** UI actions & CLI/automation tools for M19.
- [x] **MS-141**..**MS-147** M20 core features (`split_pdf_odd_even`, `crop_pages_by_percent`, `export_toc_csv`, `get_pdf_info_pairs`, `audit_page_sizes_bytes`, `export_text_blocks_json`, `audit_page_labels`) with strict guards (`BUG-173`..`182`).
- [x] **MS-148**..**MS-150** UI actions & CLI/automation tools for M20.
- [x] **MS-151**..**MS-157** M21 core features (`create_template_pdf`, `search_text_snippets`, `export_pages_as_images_zip`, `get_page_word_counts`, `export_metadata_markdown`, `find_scanned_or_blank_pages`, `reorder_pages_by_list`) with guards (`BUG-183`..`192`).
- [x] **MS-158**..**MS-160** UI actions & CLI/automation tools for M21.
- [x] **MS-161**..**MS-167** M22 core features (`reverse_outline_order`, `shift_outline_pages`, `export_form_fields_json`, `lock_form_fields`, `extract_head_tail_pages`, `audit_text_density`, `strip_pdf_javascript`) with strict guards (`BUG-193`..`202`).
- [x] **MS-168**..**MS-170** UI actions & CLI/automation tools for M22.
