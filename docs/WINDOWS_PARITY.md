# Windows-to-Linux Feature Parity Matrix

Upstream reference: **[Personal PDF Suite — Windows Edition](https://github.com/NaveenKumarYeluri/personal-pdf-windows)** (audited at commit **`71cd250`**).

This file is the single source of truth linking every Windows module and feature to its Linux counterpart so nothing is skipped when features land in either repo.

## Sync Workflow Between Repos

1. When a new feature (`FEAT-xxx`) or bug fix (`BUG-xxx`) lands in `personal-pdf-windows`:
   - Add a row here (or update its status) citing the Windows commit hash.
   - If it is a bug fix, mirror it in [BUGS.md](BUGS.md).
2. When porting a Windows change to Linux:
   - Check for Windows-only APIs (`winreg`, `C:\Windows\Fonts`, `OleInitialize`, `explorer`).
   - Adapt using the patterns in [ARCHITECTURE.md](ARCHITECTURE.md).
   - Commit with a reference in the commit message, e.g. `feat(split): add Reset button (parity with win bf81c50)`.
3. Keep personal test data (`test-docs/`, `Sign.jpg`) strictly out of Linux git.

## Core Modules

| Windows Module | Linux Module | Status | Notes / Linux Adaptations |
| --- | --- | --- | --- |
| `app/core/models.py` | `app/core/models.py` | **Ported** | Identical cross-platform dataclasses; neutral default author (`Personal PDF Suite`). |
| `app/core/ligatures.py` | `app/core/ligatures.py` | **Ported** | Includes `BUG-038` non-string guard and `?`-preserving `_BAD_STRICT`. |
| `app/core/fonts.py` | `app/core/fonts.py` | **Ported (Linux-native)** | Replaces `winreg` + Windows font dir with `fc-list` (`fontconfig`) + Linux font dirs + open-source catalog & alias mapping. Exports `get_font_archive()`. |
| `app/core/signature.py` | `app/core/signature.py` | **Ported (Linux-native)** | Adaptive ink extraction + Linux fontconfig/fallback lookup for script/serif/classic typed signatures. |
| `app/core/document_ops.py` | `app/core/document_ops.py` | **Ported** | Full core parity: split, merge, organize (with Bates preservation), watermark, Bates OCG, metadata, AES-256 encrypt, flatten forms, export image/text, atomic write. |
| `app/core/pdf_engine.py` | `app/core/pdf_engine.py` | **Mostly Ported (LNX-003, LNX-004)** | Read/render/search/TOC/links/forms/snapshots, text block extraction, vector edit/reflow, find/replace, burn-in & redactions done. Remaining: Word-Flow helpers (**LNX-004b**). |
| *(Linux new)* | `app/core/platform_paths.py` | **Ported (Linux-native)** | XDG Base Directory paths (`~/.config`, `~/.local/share`, `~/.cache`). |

## UI Modules

| Windows Module | Linux Module | Status | Notes / Linux Adaptations |
| --- | --- | --- | --- |
| `app/ui/theme.py` | `app/ui/theme.py` | **Planned (M3)** | Light/dark QSS; verify KDE/GNOME/Hyprland font & DPI rendering. |
| `app/ui/icons.py` | `app/ui/icons.py` | **Planned (M3)** | HiDPI SVG icon caching & eraser cursor. |
| `app/ui/floating_bar.py` | `app/ui/floating_bar.py` | **Planned (M3)** | Rich-text floating format toolbar. |
| `app/ui/text_editor.py` | `app/ui/text_editor.py` | **Planned (M3)** | `InPlaceTextEditor`. |
| `app/ui/sidebar.py` | `app/ui/sidebar.py` | **Planned (M3, LNX-011)** | `Pages`, `Outline`, `Notes`, **`Layers` (OCG, `MS-006`)** tabs with count badges, live filters, page labels (`MS-004`), tooltips, shortcuts (`F2`, `Delete`), context menus. |
| `app/ui/ribbon.py` | `app/ui/ribbon.py` | **Planned (M3, LNX-010)** | Keep `RibbonHeader.context_groups()` labels identical to Windows; add logical page label display (`MS-004`). |
| `app/ui/page_widget.py` | `app/ui/page_widget.py` | **Planned (M3, LNX-010)** | Canvas rendering, overlays, drag/rotate/resize, selection, dark-page invert (`MS-003`). |
| `app/ui/main_window.py` | `app/ui/main_window.py` | **Planned (M3, LNX-010..011)** | Tabs, context menus, undo/redo, recent files, shortcuts, Linux window titles, `xdg-open` / `QDesktopServices`, Two-Up (`MS-002`), Fit persistence (`MS-005`), Incremental save (`MS-009`). |
| `app/ui/dialogs.py` | `app/ui/dialogs.py` | **Planned (M4, LNX-010..011)** | Base 14 dialogs + **`CommandPaletteDialog` (`MS-001`), `AttachmentsDialog` (`MS-007`), `SanitizeDialog` (`MS-008`), `OptimizeDialog` (`MS-010`)**; drop `OleInitialize` in `PdfPrintDialog` and rely on Qt6/CUPS + Save as PDF. |
| `app/main.py` | `app/main.py` | **Bootstrap** | Headless CLI `--version` / `--check` today; launches `MainWindow` in M3. |

## Feature Checklist (Linked to Windows Baseline `71cd250`)

| Feature Area | Key Windows Features / IDs | Target Milestone | Status |
| --- | --- | --- | --- |
| Document Split | Range parse, split by ranges, split every N, TOC remap, filename preview (**FEAT-018**, **FEAT-035**, **FEAT-038**) | M1 (core), M4 (UI) | Core Ported |
| Document Merge | Multi-PDF merge, outline clamp, Reverse Order, Clear All, sizes/tooltips (**FEAT-014**, **FEAT-015**, **FEAT-017**, **FEAT-027**) | M1 (core), M4 (UI) | Core Ported |
| Page Organizer | Reorder, rotate, insert blank, delete (min 1 page), Invert Selection (`Ctrl+I`), Reset Rot. count (**FEAT-012**, **FEAT-013**, **FEAT-016**, **FEAT-039**) | M1 (core), M4 (UI) | Core Ported |
| Watermark & Stamp | Rotated text watermark, image/text stamps, live spec summaries, Reset Defaults (**FEAT-019**, **FEAT-020**, **FEAT-021**, **FEAT-028**, **FEAT-030**, **FEAT-033**) | M1 (watermark core), M4 (UI) | Core Partial |
| Bates Numbering | OCG Bates layers, format validation, range preview, Reset Defaults (**FEAT-025**, **FEAT-029**, **FEAT-031**) | M1 (core), M4 (UI) | Core Ported |
| Metadata & Security | Read/write metadata, modified count, Clear/Reset (**FEAT-022**, **FEAT-026**, **FEAT-032**), AES-256 protect + password strength (**FEAT-024**) | M1 (core), M4 (UI) | Core Ported |
| Signatures | Adaptive paper background removal, typed signature PNG, saved signature management (`QSettings`) | M1 (core), M4 (UI) | Core Ported |
| Ligature Healing | CMap repair (`\u019f`, `\ufb00-\ufb06`, `\u014c`), preserve `?`, healed-char status | M1 (core), M3 (UI) | Core Ported |
| Vector Text Editing & Reflow | In-place rich text edit, redaction + `insert_htmlbox`/`Story`, Word-Flow mode | M2 (engine), M3–M4 (UI) | Core Engine Ported (Word-Flow: LNX-004b) |
| Annotations & Redaction | Pen, highlighter, shapes, markup, sticky notes, whiteout, true MuPDF redaction | M2 (engine), M3 (UI) | Core Engine Ported |
| Search & Find/Replace | Full-text search, regex find/replace, Swap & Clear buttons (**FEAT-005**, **FEAT-034**, **FEAT-036**) | M2 (engine), M4 (UI) | Planned |
| Tabs, Sidebar & UX | Tab context menu, reopen closed tab (`Ctrl+Shift+T`), reload from disk, count badges, live filters & match tooltips (**FEAT-001**..**FEAT-011**, **FEAT-037**) | M3 | Planned |
| Printing & Export | Print preview/CUPS (`PdfPrintDialog`), duplicate-page notice (**FEAT-008**), PNG/text export, form flattening | M1 (core), M4 (UI) | Core Ported |
| Pending Windows Features | **FEAT-040** (shared ribbon color helper), **FEAT-041** (organizer Extract Selected count) | M3–M4 | Planned |
| **MS-001** Command Palette (`Ctrl+K`) | Win `f5f89f7` — fuzzy search & execute tools/dialogs/commands | M6 (**LNX-010**) | Planned (Win Done) |
| **MS-002** Two-Up / Spread View | Win `ade280b` — side-by-side view + Cover Page offset (`QSettings`) | M6 (**LNX-010**) | Planned (Win Done) |
| **MS-003** Dark-Page / Inverted Reading | Win `6305d1c` — independent page color inversion | M6 (**LNX-010**) | Planned (Win Done) |
| **MS-004** Logical PDF Page Labels | Win `017e6dc` — `i, ii, 1, A-1` in engine, ribbon, sidebar | M6 (**LNX-010**) | Planned (Win Done) |
| **MS-005** Page Fit Mode Persistence | Win `0197609` — persist `Fit Width`/`Fit Page`/`100%` | M6 (**LNX-010**) | Planned (Win Done) |
| **MS-006** OCG Layers Sidebar Panel | Win `40282c5` — toggle Optional Content Groups & re-render | M6 (**LNX-011**) | Planned (Win Done) |
| **MS-007** Embedded File Attachments | Win `dde44e1` — list, extract, add, delete embedded files | M6 (**LNX-011**) | Planned (Win Done) |
| **MS-008** Sanitize Document Dialog | Win `c6605e4` — strip metadata/JS/attachments/annots + GC rewrite | M6 (**LNX-011**) | Planned (Win Done) |
| **MS-009** Incremental (Fearless) Save | Win `2746f34` — `saveIncr()` with safe full-rewrite fallback | M6 (**LNX-011**) | Planned (Win Done) |
| **MS-010** Optimize / Compress PDF | Win `ee96aad` — downsample images, deflate, `garbage=4`, size preview | M6 (**LNX-011**) | Planned (Win Done) |
| **MS-011..MS-032** PdfCraft FM3–FM8 | Threaded comments, `/AP` streams, outlines, crop/boxes/resize/imposition, forms, signatures/security, compare/OCR/measure, CLI/MCP — see [FEATURE_MILESTONES.md](FEATURE_MILESTONES.md) | M6 (**LNX-012**) | Planned |

## Packaging Comparison

| Aspect | Windows Edition | Linux Edition |
| --- | --- | --- |
| Build host | GitHub Actions (`windows-latest`) | GitHub Actions (`archlinux:latest` container) |
| Primary artifact | `Personal-PDF-Suite-Windows.exe` (PyInstaller) | **Both** `.AppImage` and Arch Linux `PKGBUILD` (`.pkg.tar.zst`) |
| GUI test harness | `QT_QPA_PLATFORM=offscreen` | `xvfb-run` / `QT_QPA_PLATFORM=offscreen` |
| Font discovery | `winreg` + `C:\Windows\Fonts` | `fontconfig` (`fc-list`) + XDG/system font dirs |
| Printing | Qt6 `QPrinter` + `OleInitialize` | Qt6 `QPrinter` + CUPS + Save as PDF |
| Settings storage | Windows Registry (`QSettings`) | `~/.config/Personal/Personal PDF Suite.conf` (XDG) |
