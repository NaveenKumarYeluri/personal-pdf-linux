# Personal PDF Suite (Linux) — Active Backlog

> **AI agents:** read [AGENTS.md](AGENTS.md) first. Keep every item small enough to land in 1–2 single-purpose commits with tests.

Current Milestone: **M3 — Native Qt6 Viewer, Canvas & Navigation UI** (next up; **M0, M1, and LNX-003/LNX-004 core engine done**).
Windows Reference Baseline: `personal-pdf-windows` @ **`71cd250`** (includes PdfCraft `MS-001`..`MS-010` done, `MS-011`..`MS-032` planned).

> **Feature Milestone Rule:** For new features beyond the base port (`LNX-004b`..`LNX-009`), pull **`MS-XXX`** items from [docs/FEATURE_MILESTONES.md](docs/FEATURE_MILESTONES.md) and mark them `[x]` with exact commit hashes.

## Next Up (Small Tasks)

- [ ] **LNX-004b** (M2/M4) Port Word-Flow helpers in `app/core/pdf_engine.py` (`WordFlowDocument`, `build_word_flow_document`, `_prepare_word_flow_html_and_archive`, `_parse_qt_body_chunks`, `plan_word_flow_edits`, `build_pdf_from_word_flow_html`).
- [ ] **LNX-005** (M3) Port `app/ui/theme.py` and `app/ui/icons.py` plus SVG icon assets (verify no personal data).
- [ ] **LNX-006** (M3) Port `app/ui/floating_bar.py`, `app/ui/text_editor.py`, `app/ui/sidebar.py`, `app/ui/ribbon.py`.
- [ ] **LNX-007** (M3) Port `app/ui/page_widget.py` and `app/ui/main_window.py` with Linux branding (`Personal PDF Suite — Linux Edition`) and `QDesktopServices` / `xdg-open` verification.
- [ ] **LNX-008** (M4) Port `app/ui/dialogs.py`, including CUPS-ready `PdfPrintDialog` (without Windows `OleInitialize`), plus Windows **BUG-043**, **FEAT-040**, **FEAT-041**.
- [ ] **LNX-009** (M5) Add `assets/personal-pdf-suite.desktop`, PyInstaller spec for Linux, and build **both** `.AppImage` and Arch `PKGBUILD` (`.pkg.tar.zst`) artifacts in `.github/workflows/build-linux.yml`.
- [ ] **LNX-010** (M6 / FM1) Port Windows `MS-001`..`MS-005`: Command Palette (`f5f89f7`), Two-Up spread view (`ade280b`), Dark-Page reading mode (`6305d1c`), logical Page Labels (`017e6dc`), and Page Fit persistence (`0197609`).
- [ ] **LNX-011** (M6 / FM2) Port Windows `MS-006`..`MS-010`: OCG Layers sidebar panel (`40282c5`), Attachments manager (`dde44e1`), Sanitize Document (`c6605e4`), Incremental Save (`2746f34`), and Optimize/Compress PDF (`ee96aad`).
- [ ] **LNX-012** (M6 / FM3–FM8) Implement remaining PdfCraft milestones **`MS-011`..`MS-032`** from [docs/FEATURE_MILESTONES.md](docs/FEATURE_MILESTONES.md) (threaded comments, `/AP` streams, outline editor, crop/boxes/resize/imposition, forms authoring/exchange, security/signatures/redaction audit, compare/OCR/measure, CLI/automation/MCP).

## Completed in Initial Setup

- `f5b738c` — `chore(git): harden gitignore to exclude personal data and build outputs`
- `274b009` — `chore(config): add pyproject.toml with pytest configuration`
- `c18b4ee` — `docs(readme): link Windows reference repo and document map`
- `cb4531c` — `docs(ai): add AGENTS.md onboarding guide and hard invariants`
- `b418364` — `docs(ai): add CLAUDE.md and Copilot instructions`
- `f568a9d` — `docs(backlog): initialize active Linux task queue`
- `97611c8` — `docs(milestones): add phased M0-M5 Linux delivery roadmap`
- `7cfa53e` — `docs(bugs): add Linux bug tracker and Windows upstream mapping`
- `d92a8b6` — `docs(parity): add Windows-to-Linux feature parity matrix`
- `983a33c` — `docs(arch): document Linux adaptation layer and font aliasing`
- `6e3ec9f` — `docs(policy): document small commits, privacy, and Indian naming`
- `ad8b6a6` — `docs(ci): document GitHub Actions builds and light local checks`
- `9e88284` — `docs(contributing): add short contributor checklist`
- `aabfec5` — `feat(models): port cross-platform PDF dataclasses`
- `ee437d3` — `feat(ligatures): port CMap ligature healer (parity with win ed85022, ba70058)`
- `8ed8208` — `feat(fonts): add Linux fontconfig discovery and alias mapping`
- `1315d2f` — `feat(signature): port ink removal and Linux typed signature renderer`
- `248ffe4` — `feat(ops): port split, merge, organize, watermark, metadata, and AES-256 ops`
- `2391381` — `feat(main): add CLI bootstrap with --version and --check probes`
- `2e6df10` — `test(core): add synthetic unit tests using Indian sample names`
- `cdba1cd` — `ci(linux): run compileall, --check probe, and xvfb pytest suite`
- `8688080` — `ci(arch): switch build and test job to archlinux:latest container`
- `98829c4` — `refactor(fonts): drop unused get_windows_font_archive alias`
- `e2f9928` — `docs(onboarding): remove Windows snippets and use Arch Linux commands`
- `cd9f500` — `docs(arch): align CI and environment docs with archlinux:latest`
- `18963eb` — `docs(backlog): record Arch Linux cleanup commits`
- `d30ebbf` — `docs(packaging): commit to both AppImage and PKGBUILD in Arch CI`
- `52734e3` — `feat(ops): port Bates OCG, form flatten, image/text export (LNX-001)`
- `b737b71` — `feat(paths): add Linux XDG Base Directory helpers (LNX-002)`
- `93f2296` — `test(core): cover Bates OCG, flatten, export, and XDG platform paths`
- `88622d4` — `docs(m1): mark LNX-001, LNX-002, and M1 complete with commit hashes`
- `a34b7f8` — `feat(engine): port core PDFDocumentEngine read, render, search, TOC (LNX-003)`
- `dd744fd` — `test(engine): add PDFDocumentEngine core tests with Indian fixtures`
- `b57609d` — `docs(m2): mark LNX-003 done with commit hashes`
- `9ac9aa8` — `feat(engine): add HTML split, measure, and reflow helpers (LNX-004)`
- `5c7bf63` — `feat(engine): port text block edit, reflow, and burn-in pipeline (LNX-004)`
- `c9940e2` — `test(engine): cover text edit, reflow, find/replace, burn-in, redaction`
- `1790f91` — `docs(m2): mark LNX-004 complete and hand off LNX-004b..LNX-009`
- `4ea648f` — `docs(milestones): mirror PdfCraft feature milestones MS-001..MS-032 from Windows 71cd250`
