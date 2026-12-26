# CI & Build Strategy — Arch Linux via GitHub Actions

## Policy
- **Full application builds, tests, and packaging run in Arch Linux (`archlinux:latest`) via GitHub Actions** ([.github/workflows/build-linux.yml](../.github/workflows/build-linux.yml)).
  - Do **not** run heavy packaging (`pyinstaller`, `appimagetool`, `makepkg`) locally.
  - This guarantees reproducible Arch Linux builds matching [PKGBUILD](../PKGBUILD).
- **Light checks allowed locally on Arch Linux:**
  - `python -m compileall -q app tests`
  - `pytest -v tests/test_core_engine.py` (or targeted `-k` filters)
  - `QT_QPA_PLATFORM=offscreen pytest -o faulthandler_timeout=15 -v`
  - `python -m app.main --check`

## GitHub Actions Workflow (`archlinux:latest`)

Triggered on `push` / `pull_request` to `main`/`master` and manual `workflow_dispatch`:

### Current (M0–M1)
1. Checkout repository inside `archlinux:latest` container.
2. Install Arch packages via `pacman -Syu --noconfirm --needed`:
   - `python`, `pyside6`, `python-pymupdf`, `python-pillow`, `python-numpy`
   - `python-pytest`, `python-pytest-qt`, `xorg-server-xvfb`
   - `fontconfig`, `ttf-liberation`, `ttf-dejavu`, `noto-fonts`, `ttf-carlito`, `ttf-caladea`
3. Refresh font cache (`fc-cache -f`).
4. Run `python -m compileall -q app tests`, `python -m app.main --version`, and `python -m app.main --check`.
5. Run `xvfb-run -a pytest -o faulthandler_timeout=30 -v`.

### Planned (M3–M5)
- Full headless `xvfb-run` GUI test suite (`tests/test_gui_app.py`).
- Build and upload **both** release artifacts via GitHub Actions (`archlinux:latest`):
  1. Arch Linux `PKGBUILD` validation and `.pkg.tar.zst` package build.
  2. Portable `.AppImage` (`Personal-PDF-Suite-Linux-x86_64.AppImage`).

## Light Arch Linux Commands

```bash
sudo pacman -S --needed python pyside6 python-pymupdf python-pillow python-numpy python-pytest python-pytest-qt fontconfig ttf-liberation ttf-dejavu noto-fonts ttf-carlito ttf-caladea
python -m compileall -q app tests
pytest -v tests/test_core_engine.py
python -m app.main --check
```
