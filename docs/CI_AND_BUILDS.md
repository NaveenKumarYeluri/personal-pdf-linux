# CI & Build Strategy — Arch Linux via GitHub Actions

## Policy
- **Full application builds, tests, and packaging run in Arch Linux (`archlinux:latest`) via GitHub Actions** ([.github/workflows/build-linux.yml](../.github/workflows/build-linux.yml)).
  - Do **not** run heavy packaging (`pyinstaller`, `appimagetool`, `makepkg`) locally.
  - This guarantees reproducible Arch Linux builds matching [PKGBUILD](../PKGBUILD).
- **Always use the latest versions when building (no deprecated runtimes):**
  - Pin GitHub Actions to their **latest major versions running on Node.js 24+** (e.g., `actions/checkout@v7`, `actions/upload-artifact@v7`) — avoid deprecated Node 20 actions such as `actions/checkout@v4`.
  - Keep the build container on `archlinux:latest` and upgrade packages with `pacman -Syu --noconfirm --needed` so Python, Qt6 (`pyside6`, `qt6-svg` for `PySide6.QtSvg` icons), PyMuPDF, Pillow, NumPy, and packaging tools stay current.
  - Periodically check and bump any newly added Actions, PyInstaller/AppImage tooling, and `requirements.txt` floors whenever upstream releases land.
- **Light checks allowed locally on Arch Linux:**
  - `python -m compileall -q app tests`
  - `pytest -v tests/test_core_engine.py` (or targeted `-k` filters)
  - `QT_QPA_PLATFORM=offscreen pytest -o faulthandler_timeout=15 -v`
  - `python -m app.main --check`
  - `desktop-file-validate assets/personal-pdf-suite.desktop`
  - `appstreamcli validate --no-net --override=cid-desktopapp-is-not-rdns=pedantic assets/personal-pdf-suite.metainfo.xml`
  - `sh -n packaging/AppRun packaging/appimage-launcher.sh packaging/launcher.sh && bash -n PKGBUILD`

## GitHub Actions Workflow (`archlinux:latest`)

Triggered on `push` / `pull_request` to `main`/`master` and manual `workflow_dispatch`:

1. Checkout repository inside `archlinux:latest` container.
2. Install Arch packages via `pacman -Syu --noconfirm --needed`:
   - `base-devel`, `shadow`, `curl`, `squashfs-tools`, `desktop-file-utils`, `appstream`
   - `python`, `python-pip`, `pyside6`, `qt6-svg`, `python-pymupdf`, `python-pillow`, `python-numpy`
   - `python-pytest`, `python-pytest-qt`, `xorg-server-xvfb`
   - `fontconfig`, `ttf-liberation`, `ttf-dejavu`, `noto-fonts`, `ttf-carlito`, `ttf-caladea`
3. Refresh font cache (`fc-cache -f`).
4. Validate desktop entry, AppStream metadata, launcher/AppRun shell scripts, and `PKGBUILD` syntax.
5. Run `python -m compileall -q app tests`, `python -m app.main --version`, and `python -m app.main --check`.
6. Run the full headless test suite: `xvfb-run -a pytest -o faulthandler_timeout=30 -v`.
7. Build the PyInstaller onedir bundle from [personal-pdf-suite.spec](../personal-pdf-suite.spec) and smoke-test `--version` / `--check`.
8. Assemble `Personal-PDF-Suite.AppDir` (copying root desktop/icon metadata files) and build `dist-linux/Personal-PDF-Suite-Linux-x86_64.AppImage` with `appimagetool`; smoke-test the bundled AppImage.
9. Build the Arch package as a non-root user with `makepkg --nodeps --noconfirm`, producing `dist-linux/personal-pdf-suite-*.pkg.tar.zst`.
10. Upload artifacts with `actions/upload-artifact@v7`:
    - `Personal-PDF-Suite-Linux-AppImage` (`dist-linux/*.AppImage`)
    - `Personal-PDF-Suite-Arch-Linux-Package` (`dist-linux/*.pkg.tar.zst`)

### Packaging Layout
- Desktop entry: `assets/personal-pdf-suite.desktop` (`Exec=personal-pdf-suite %F`, `Icon=personal-pdf-suite`).
- AppStream metadata: `assets/personal-pdf-suite.metainfo.xml` (version `0.1.0`, component id `personal-pdf-suite.desktop`; the non-RDNS component id warning is lowered to pedantic in validation so CI stays strict on other issues).
- Icons: `assets/personal-pdf-suite.png` (512×512) and `assets/personal-pdf-suite.svg`.
- Launchers: `packaging/AppRun` (AppImage entry point), `packaging/appimage-launcher.sh` (AppDir `usr/bin` wrapper), `packaging/launcher.sh` (Arch `/usr/bin/personal-pdf-suite` wrapper).
- Arch package installs sources under `/usr/lib/personal-pdf-suite`, launch wrapper under `/usr/bin`, metadata under `/usr/share/applications`, `/usr/share/metainfo`, and icons under `/usr/share/icons/hicolor`; runtime dependencies include `pyside6` and `qt6-svg`.
- `qt6-svg` provides `libQt6Svg.so.6` required by `PySide6.QtSvg` (SVG icons); Arch's `pyside6` package does not pull it automatically (`cde8bfc`).

## Light Arch Linux Commands

```bash
sudo pacman -S --needed python pyside6 qt6-svg python-pymupdf python-pillow python-numpy python-pytest python-pytest-qt desktop-file-utils appstream fontconfig ttf-liberation ttf-dejavu noto-fonts ttf-carlito ttf-caladea
python -m compileall -q app tests
pytest -v tests/test_core_engine.py
python -m app.main --check
desktop-file-validate assets/personal-pdf-suite.desktop
appstreamcli validate --no-net --override=cid-desktopapp-is-not-rdns=pedantic assets/personal-pdf-suite.metainfo.xml
```
