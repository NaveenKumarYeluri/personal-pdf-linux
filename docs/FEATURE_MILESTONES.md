# Feature Milestones — Personal PDF Suite (Linux Edition, PdfCraft Reference)

Upstream references:
- **Windows Edition:** [personal-pdf-windows/MILESTONES.md](https://github.com/NaveenKumarYeluri/personal-pdf-windows/blob/main/MILESTONES.md) (audited at commit **`71cd250`**)
- **Feature Reference:** [storytold/pdfcraft](https://github.com/storytold/pdfcraft) (pure-Rust, offline-first PDF workbench)

> **Workflow Rule (AI & contributors):** Every new `feat(...)` task beyond the base Windows port (`LNX-004b`..`LNX-009`) must be pulled from the open **`MS-XXX`** items below. When completing an item on Linux:
> 1. Change `[ ]` to `[x]` and append the exact Linux commit hash (e.g., ``(`abc1234`)``).
> 2. Mirror the completed commit in [BACKLOG.md](../BACKLOG.md) and update [WINDOWS_PARITY.md](WINDOWS_PARITY.md).
> 3. Keep bug fixes tracked in [BUGS.md](BUGS.md).

> **Milestone Naming Note:** Linux porting phases (`M0`–`M5` + `M6`) live in [MILESTONES.md](MILESTONES.md). This file tracks the 32 PdfCraft feature milestones (**`MS-001`..`MS-032`**, grouped as **FM1–FM8** matching Windows `M1–M8`).

---

## Parity Baseline (Already Targeted by Base Port `LNX-001`..`LNX-009`)

Do **not** re-design these capabilities; they are part of the core Windows-to-Linux port (`488fa0a`):
- Multi-tab PDF viewer, recent files, reopen closed tab, reload from disk, light/dark UI theme & accent colors
- Zoom controls, page navigation, full-text search, vector Find & Replace (`Ctrl+F` / `Ctrl+H` / `F3`)
- Organize Pages visual grid (reorder, rotate, duplicate, blank page, reverse, extract, delete)
- Split (by ranges / every N pages), Merge (with outline preservation), Bates/Header/Footer OCG numbering
- Annotations & markup: freehand ink/highlighter, shapes (rect/ellipse/line/arrow), text highlight/underline/strikethrough, sticky notes (rich text, color, lock), text boxes, stamps, watermarks
- Local Fill & Sign: draw/type/upload signatures with adaptive paper background removal and saved signature reuse
- Interactive PDF form filling, link navigation, and form flattening
- True MuPDF redaction boxes, whiteout boxes, AES-256 encryption, metadata editing, print preview (CUPS) & PDF output
- In-place vector text editing, downward reflow, and continuous Word-Flow document editing
- Ligature / broken ToUnicode CMap text healing and clean reading-order text export

## Out of Scope (Matching PdfCraft's Local-First Philosophy)

- Cloud accounts, telemetry, analytics, or online sync
- Cloud e-signature request workflows / shared cloud review servers
- Cloud-only AI assistants (any automation/MCP integration stays strictly local and opt-in)
- WebAssembly / browser port (this repo targets native Arch Linux / desktop Linux via Python + PySide6 + PyMuPDF)

---

## FM1 — Navigation, Reading Modes & Command Palette *(Windows M1: Done at `71cd250`)*

Queued on Linux under **`LNX-010`** (port right after `LNX-007` / `LNX-008`):

- [ ] **MS-001** **Command Palette (`Ctrl+K`)** *(Win: `f5f89f7`)* — `app/ui/dialogs.py`, `app/ui/main_window.py`
  Fuzzy-search and execute any tool, mode switch, dialog, or menu command from the keyboard.
- [ ] **MS-002** **Two-Up / Spread View Mode** *(Win: `ade280b`)* — `app/ui/main_window.py`
  Side-by-side two-page viewing with optional Cover Page offset toggle (persisted via `QSettings` / XDG config).
- [ ] **MS-003** **Dark-Page / Inverted Reading Mode** *(Win: `6305d1c`)* — `app/ui/page_widget.py`, `app/ui/main_window.py`
  Toggleable page-content color inversion for comfortable night reading, independent of the app UI theme.
- [ ] **MS-004** **Page Labels Support** *(Win: `017e6dc`)* — `app/core/pdf_engine.py`, `app/ui/ribbon.py`, `app/ui/sidebar.py`
  Parse and display logical PDF page labels (e.g., `i, ii, 1, 2, A-1`) alongside physical page numbers in navigation, sidebar thumbnails, and ribbon tooltip.
- [ ] **MS-005** **Page Fit Mode Persistence** *(Win: `0197609`)* — `app/ui/main_window.py`
  One-click `Fit Width`, `Fit Page`, and `Actual Size (100%)` modes synced across window resizes and saved in XDG preferences.

## FM2 — Document Layers, Attachments & Safe Saving *(Windows M2: Done at `71cd250`)*

Queued on Linux under **`LNX-011`** (port core helpers with `document_ops.py` / `pdf_engine.py` and UI with `LNX-006`–`LNX-008`):

- [ ] **MS-006** **Layers (Optional Content / OCG) Sidebar Panel** *(Win: `40282c5`)* — `app/core/pdf_engine.py`, `app/ui/sidebar.py`
  List PDF Optional Content Groups, toggle layer visibility on/off, and re-render pages immediately.
- [ ] **MS-007** **Embedded File Attachments Panel** *(Win: `dde44e1`)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  Inspect, extract/save, add, and delete embedded files stored inside a PDF.
- [ ] **MS-008** **Sanitize Document Dialog** *(Win: `c6605e4`)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  Selectively strip metadata, JavaScript actions, embedded attachments, and optional annotations with garbage-collected rewrite.
- [ ] **MS-009** **Incremental (Fearless) Save Mode** *(Win: `2746f34`)* — `app/core/pdf_engine.py`, `app/ui/main_window.py`
  Support appending changes (`saveIncr()`) so original raw bytes remain untouched when safe, falling back cleanly when full rewrite is required.
- [ ] **MS-010** **Optimize / Compress PDF Dialog** *(Win: `ee96aad`)* — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`
  Downsample oversized embedded images, apply deflate + garbage collection (`garbage=4`), and preview before/after byte size.

## FM3 — Review, Threaded Comments & Outlines *(Planned on Windows & Linux)*

- [ ] **MS-011** **Threaded Comment Replies** — `app/core/models.py`, `app/ui/dialogs.py`, `app/ui/sidebar.py`
  Add reply threads to sticky notes with author/timestamp metadata, displayed nested in the note dialog and Notes sidebar.
- [ ] **MS-012** **Review Status & Notes Filtering** — `app/core/models.py`, `app/ui/sidebar.py`
  Assign annotation review states (`None`, `Accepted`, `Rejected`, `Cancelled`, `Completed`) and filter the Notes tab by type, author, or status.
- [ ] **MS-013** **Explicit Annotation Appearance Streams (`/AP`)** — `app/core/pdf_engine.py`
  Write explicit appearance streams when exporting highlights, ink, shapes, stamps, and notes for faithful rendering in Evince/Okular/Chrome/Acrobat.
- [ ] **MS-014** **Full Bookmark / Outline Tree Editor** — `app/core/pdf_engine.py`, `app/ui/sidebar.py`
  Create nested child bookmarks, indent/outdent hierarchy, reorder items, and edit target page/destination.

## FM4 — Page Geometry & Print Production *(Planned on Windows & Linux)*

- [ ] **MS-015** **Crop Pages Tool** — `app/core/document_ops.py`, `app/ui/dialogs.py`, `app/ui/page_widget.py`
  Interactive crop marquee and numeric margin dialog with Apply to Current/Range/All and Reset CropBox.
- [ ] **MS-016** **Page Boxes Inspector & Editor** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  View and adjust `MediaBox`, `CropBox`, `BleedBox`, `TrimBox`, and `ArtBox` dimensions per page or range.
- [ ] **MS-017** **Resize / Scale Pages** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Normalize mixed-size documents to standard targets (A4, Letter, Legal, custom pt/mm/in) with aspect-fit scaling.
- [ ] **MS-018** **Booklet & N-Up Imposition** — `app/ui/dialogs.py` (`PdfPrintDialog`)
  Support 2-up, 4-up, and folded booklet page imposition in CUPS print preview and PDF print output.

## FM5 — Interactive Form Authoring & Data Exchange *(Planned on Windows & Linux)*

- [ ] **MS-019** **Form Data Import / Export (JSON / FDF / XFDF)** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Export interactive form values to JSON/FDF/XFDF and import them back into matching fields.
- [ ] **MS-020** **Form Field Properties Inspector** — `app/core/pdf_engine.py`, `app/ui/dialogs.py`
  Inspect and edit field name, tooltip, default value, required/read-only flags, max length, and combo/list options.
- [ ] **MS-021** **Interactive Form Authoring** — `app/ui/page_widget.py`, `app/ui/ribbon.py`
  Place new text fields, checkboxes, radio groups, dropdowns, push buttons, and signature fields directly on pages.
- [ ] **MS-022** **Reset Form & Required-Field Validation** — `app/core/pdf_engine.py`, `app/ui/main_window.py`
  One-click reset of all interactive fields to default values and visual highlight for empty required fields.

## FM6 — Deep Security, Redaction & Digital Signatures *(Planned on Windows & Linux)*

- [ ] **MS-023** **Search-and-Redact & Multi-Phase Audit** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Find all text/regex hits (e.g., emails, ID numbers, phone numbers) across pages, preview and mark redactions, remove underlying text/images/vectors + hidden info, and rewrite with garbage collection.
- [ ] **MS-024** **Digital Signature Inspector & Verification** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Detect `/Sig` widgets, display signer subject, timestamp, byte-range coverage, and modification status since signing.
- [ ] **MS-025** **Local PKCS#12 (`.pfx`) Digital Signing** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Sign PDFs offline using a user-supplied local certificate with visible or invisible signature field (opt-in crypto dependency check; never commit real certificates).
- [ ] **MS-026** **Security & Permissions Inspector / Unlock Save** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Show encryption scheme, owner/user protection state, and permission flags; allow authenticated save-without-password decryption.

## FM7 — Compare, Local OCR & Calibrated Measurements *(Planned on Windows & Linux)*

- [ ] **MS-027** **Compare Two PDFs Dialog** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Extract text diffs and rasterized visual page-pair diffs between two PDFs with summary counts and jump-to-change navigation.
- [ ] **MS-028** **Local Offline OCR (Tesseract Backend)** — `app/core/document_ops.py`, `app/ui/dialogs.py`
  Detect scanned/image-only pages, run opt-in local Tesseract OCR (`pacman -S tesseract tesseract-data-eng`) with progress/cancel, and embed a searchable invisible text layer.
- [ ] **MS-029** **Calibrated 2D Measurement Tools & CSV Export** — `app/core/models.py`, `app/ui/page_widget.py`, `app/ui/dialogs.py`
  Distance, perimeter, and area measurements with user-calibrated scale ratio (e.g., `1 cm = 1 m` / `1 in = 10 ft`) and CSV export.

## FM8 — Headless CLI & Local Automation *(Planned on Windows & Linux)*

- [ ] **MS-030** **Headless CLI (`python -m app.cli`)** — `app/cli.py`
  Expose core engine/document ops (`inspect`, `search`, `split`, `merge`, `rotate`, `watermark`, `bates`, `redact`, `metadata`, `export-images`, `export-text`) with JSON output option (works great in Arch shell scripts/pipes).
- [ ] **MS-031** **Shared Automation Tool Registry** — `app/core/automation.py`
  Central schema/tool table decoupled from Qt widgets so CLI and optional agent control channels share validated operations.
- [ ] **MS-032** **Opt-In Local MCP Server** — `app/mcp_server.py`
  Stdio Model Context Protocol server exposing the local automation tool table for local AI agents (strictly opt-in, offline, zero telemetry).

---

## Linux-Specific Testing Notes for FM1–FM8

- Use fictional **Indian names** in all synthetic test PDFs, comments, signatures, and form fixtures (e.g., *Aarav Sharma*, *Priya Nair*, *Rohan Verma*, *Ananya Iyer*, *Vikram Patel*, *Meera Deshmukh*, *Kabir Reddy*, *Sneha Kulkarni*).
- Optional runtime dependencies (e.g., `tesseract` for `MS-028`, PKCS#12 crypto library for `MS-025`) must degrade gracefully with clear user-facing dialogs when not installed.
- Verify new UI dialogs and sidebar tabs (`Layers`, `CommandPaletteDialog`, `AttachmentsDialog`, `SanitizeDialog`, `OptimizeDialog`) under `xvfb-run` in `archlinux:latest` CI.
