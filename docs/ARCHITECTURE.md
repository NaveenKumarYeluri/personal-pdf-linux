# Architecture — Personal PDF Suite (Linux Edition)

## Design Philosophy
Over 90% of [Personal PDF Suite — Windows Edition](https://github.com/NaveenKumarYeluri/personal-pdf-windows) is pure cross-platform **Python 3.13 + PySide6 (Qt 6) + PyMuPDF (MuPDF)**. Rather than rewriting the suite from scratch, the Linux edition preserves the exact module structure and isolates OS-specific behavior into thin, well-tested adapters.

```mermaid
flowchart TD
    UI["app/ui (PySide6 Qt6 — Wayland & X11)"] --> Engine["app/core/pdf_engine.py (MuPDF Story + TextWriter)"]
    UI --> Ops["app/core/document_ops.py (Split/Merge/Organize/Security)"]
    UI --> Sig["app/core/signature.py (Pillow + NumPy)"]
    Engine --> Fonts["app/core/fonts.py (fontconfig + Alias Map)"]
    Engine --> Lig["app/core/ligatures.py (CMap Healing)"]
    Engine --> Models["app/core/models.py (Dataclasses)"]
    Ops --> Fonts
    Ops --> Lig
    Sig --> Fonts
```

## Windows-to-Linux Adaptation Audit

Auditing `personal-pdf-windows` at `488fa0a` identified only **5 OS-specific surfaces**:

| Surface | Windows Implementation | Linux Replacement |
| --- | --- | --- |
| Font discovery (`app/core/fonts.py`) | `winreg` registry scan + `C:\Windows\Fonts` | `fontconfig` (`fc-list`) + `/usr/share/fonts`, `/usr/local/share/fonts`, `~/.local/share/fonts`, `~/.fonts` + open-source catalog (`Liberation`, `DejaVu`, `Noto`, `Carlito`, `Caladea`, `Ubuntu`, `FreeSans/Serif/Mono`) |
| Typed signature fonts (`app/core/signature.py`) | Hardcoded `C:\Windows\Fonts\segoesc.ttf`, etc. | Dynamic lookup via `fontconfig` / Linux font paths with safe `ImageFont.load_default()` fallback |
| Printing (`app/ui/dialogs.py`) | `ctypes.windll.ole32.OleInitialize(None)` + `QPrinter` | Remove Windows `OleInitialize`; use Qt6 `QPrinter` with CUPS backend + `Save as PDF File...` |
| Desktop links & folders (`app/ui/main_window.py`) | `QDesktopServices.openUrl(...)` | Keep `QDesktopServices.openUrl(...)` (routes through `xdg-open` / portal on Linux) and report status warnings on failure |
| App branding & storage | `"Personal PDF Suite — Windows Edition"`, Registry `QSettings` | `"Personal PDF Suite — Linux Edition"`, XDG INI config (`~/.config/Personal/Personal PDF Suite.conf`) |

## Font Aliasing Strategy (PDF Compatibility)
PDFs authored on Windows frequently reference proprietary fonts (`Calibri`, `Cambria`, `Arial`, `Times New Roman`, `Consolas`). On Linux, `app/core/fonts.py` maps them to metric-compatible open-source equivalents when installed:
- `Calibri` -> `Carlito`, `Liberation Sans`, `Noto Sans`, `DejaVu Sans`
- `Cambria` -> `Caladea`, `Liberation Serif`, `Noto Serif`, `DejaVu Serif`
- `Arial` / `Helvetica` -> `Liberation Sans`, `Noto Sans`, `DejaVu Sans`
- `Times New Roman` -> `Liberation Serif`, `Noto Serif`, `DejaVu Serif`
- `Consolas` / `Courier New` -> `Liberation Mono`, `DejaVu Sans Mono`, `Noto Sans Mono`

## Core Safety Invariants
1. **Resource cleanup**: Every `pymupdf.open(...)` call is paired with `try ... finally: doc.close()`.
2. **Atomic file writes**: `write_bytes_atomic` uses a unique temp file in the destination directory (`tempfile.mkstemp`), flushes, atomically replaces via `os.replace`, and deletes the temp file on failure.
3. **Strict input validation**: Reject `bool`, `None`, non-string text, and non-finite floats (`math.isfinite`) across split ranges, watermarks, signatures, metadata, and encryption.
4. **ToUnicode integrity**: Preserve literal `?` during ligature healing and repair MuPDF subset CMap glyph collisions.
5. **Single-page invariant**: Never allow deleting the last remaining page in a document.
6. **Zero network / telemetry**: All PDF operations execute 100% locally offline.

## Target Linux Environments
- **CI & build environment**: Arch Linux container (`archlinux:latest`) on GitHub Actions using official `pacman` packages (`pyside6`, `python-pymupdf`, `python-pillow`, `python-numpy`, `python-pytest`, `python-pytest-qt`, `xorg-server-xvfb`, `fontconfig`, `ttf-liberation`, `ttf-dejavu`, `noto-fonts`, `ttf-carlito`, `ttf-caladea`).
- **Desktop targets**: Arch Linux rolling on X11 and Wayland (KDE Plasma, GNOME, Hyprland, Sway).
