# Bug Tracker — Personal PDF Suite (Linux Edition)

Tracks both **Linux-specific bugs** (`LNX-BUG-xxx`) and **upstream Windows bugs** (`WIN-BUG-xxx`) imported from [personal-pdf-windows/BACKLOG.md](https://github.com/NaveenKumarYeluri/personal-pdf-windows/blob/main/BACKLOG.md) so regressions fixed on Windows never reappear on Linux.

## Open Bugs

### Linux-Specific Bugs
- [ ] **LNX-BUG-001** `app/core/fonts.py` (`_discover_fontconfig_fonts`): Add a caching invalidation helper or optional test override so CI can validate fallback behavior cleanly when `fc-list` is absent or returns malformed lines.
- [ ] **LNX-BUG-002** `app/core/signature.py` (`render_typed_signature_png`): Verify cursive/italic appearance under Arch Linux minimal installs (where only `noto-fonts` or `ttf-dejavu` may be present).

### Open Upstream Windows Bugs (to Fix During Port)
- [ ] **WIN-BUG-043** `app/ui/dialogs.py` (`SplitDialog.__init__`): Guard `total_pages` against `bool`, negative, and non-integer values before configuring `every_n_spin` and range validation. *(Target: M4)*

## Prevented / Ported Upstream Windows Bugs

These fixes from `personal-pdf-windows` (up to `488fa0a`) are **already built into** the initial Linux core modules:

| Linux Status | Upstream Ref | Summary | Linux Location |
| --- | --- | --- | --- |
| Ported | `ed85022` (**BUG-038**) | Guard non-string inputs in `heal_pdf_text` | `app/core/ligatures.py` |
| Ported | `ba70058` | Preserve literal `?` in URLs/prose during ligature healing | `app/core/ligatures.py` |
| Ported | `6969511` (**BUG-030**) | Guard non-string `name` and `color_hex` in `render_typed_signature_png` | `app/core/signature.py` |
| Ported | `c875536` (**BUG-026**) | Guard invalid threshold values in `extract_signature_ink_bytes` | `app/core/signature.py` |
| Ported | `a7349be` (**BUG-029**) | Guard non-string inputs in `_hex_to_rgb01` | `app/core/document_ops.py` |
| Ported | `5ab98dd` (**BUG-032**) | Guard non-string `range_str` in `parse_page_ranges` | `app/core/document_ops.py` |
| Ported | `2d73139` (**BUG-019**) | Validate `total_pages` is a positive integer in `parse_page_ranges` | `app/core/document_ops.py` |
| Ported | `a548db8` (**BUG-018**) | Use `re.ASCII` for digit matching in `parse_page_ranges` | `app/core/document_ops.py` |
| Ported | `13dbae4` (**BUG-031**) | Guard non-string `base_name` in `_clean_pdf_stem` | `app/core/document_ops.py` |
| Ported | `8ddfe47` (**BUG-021**) | Skip malformed TOC entries in `_remap_toc_for_page_range` | `app/core/document_ops.py` |
| Ported | `b02fb4e` (**BUG-020**) | Clamp outline page numbers to each source PDF bounds in `merge_pdfs` | `app/core/document_ops.py` |
| Ported | `aeeb497` (**BUG-022**) | Skip malformed TOC entries in `organize_pages` | `app/core/document_ops.py` |
| Ported | `39c6e21` (**BUG-012**) | Validate `pages_per_file` strictly in `split_pdf_every_n` | `app/core/document_ops.py` |
| Ported | `05730aa` (**BUG-015**) | Guard non-finite opacity/angle and invalid `font_size` in `apply_watermark` | `app/core/document_ops.py` |
| Ported | `ee7e32b` (**BUG-016**) | Normalize `None` metadata values to empty strings in `update_metadata` | `app/core/document_ops.py` |
| Ported | `0820553` (**BUG-035**) | Guard non-string password in `encrypt_pdf_aes256` | `app/core/document_ops.py` |
| Ported | `bd76f6b` (**BUG-017**) | Use unique temp file and clean up on failure in `write_bytes_atomic` | `app/core/document_ops.py` |
| Ported | `bd7fa83` (**BUG-034**) | Guard non-string `fmt_str` and `prefix` in `format_bates_label` | `app/core/document_ops.py` |
| Ported | `c69f24f` (**BUG-024**), `d38a217` | Guard `bool`, `None`, and non-finite fields in `normalize_bates_config` | `app/core/document_ops.py` |
| Ported | `b5d9934` (**BUG-036**), `863fff9` (**BUG-014**), `fc5370d` (**BUG-004**) | Strictly validate `page_idx`, `dpi`, and `fmt` in `export_page_image` | `app/core/document_ops.py` |
| Ported | `80f19f2` | Clamp TOC page indices to document bounds in `get_toc` | `app/core/pdf_engine.py` |
| Ported | `b11cc4b` | Prune empty page dicts in `remove_in_place_edit` | `app/core/pdf_engine.py` |

## Upstream Bugs Queued for M3–M4

| Upstream Ref | Summary | Target Milestone |
| --- | --- | --- |
| `3b11134`, `83744ec`, `8bbcf5c` (**BUG-027**), `c32ee93` (**BUG-040**), `73be7d4` (**BUG-041**) | Canvas, icons, and ribbon color/angle guards | M3 |
| `7ed29e4` (**BUG-042**), `8c1e46a`, `e650b26`, `2070639` (**BUG-010**), `6d3a17d` (**BUG-013**), `d8cd99e` (**BUG-011**) | Sidebar, tab context menu, link warnings | M3 |
| `e3f6b82` (**BUG-039**), `88e945a` (**BUG-033**), `421f956` (**BUG-028**), `8ec69b4` (**BUG-025**), `389aa2c` (**BUG-037**), `f9886f1` (**BUG-007**), `046bd7b` (**BUG-001**), `2548a59` (**BUG-006**), `1acb517` (**BUG-009**) | Dialog input, print dedupe, signature QSettings resilience | M4 |

## Filing a New Bug

Use this template when adding an entry under `Open Bugs`:

```markdown
- [ ] **LNX-BUG-XXX** `path/to/file.py` (`SymbolName`): Concise description of symptom, root cause, and expected behavior. *(OS/DE if relevant, e.g. Arch + Hyprland/Wayland)*
```
