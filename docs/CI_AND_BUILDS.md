# CI & Build Strategy — GitHub Actions First

## Policy
- **Full application builds and packaging run ONLY in GitHub Actions** ([.github/workflows/build-linux.yml](../.github/workflows/build-linux.yml)).
  - Do **not** run `pyinstaller`, `appimagetool`, `makepkg`, or heavy container builds on the developer laptop.
  - This keeps laptop CPU/RAM/disk usage low and guarantees clean, reproducible Linux artifacts.
- **Light development checks are welcome on the laptop:**
  - Running `python -m compileall -q app tests`
  - Running `pytest -v tests/test_core_engine.py` (or targeted `-k` filters)
  - Running lightweight offscreen Qt checks when testing a single widget (`QT_QPA_PLATFORM=offscreen`)
  - Checking git status and commit history

## GitHub Actions Workflow Jobs

### Current (M0–M1)
Triggered on `push` / `pull_request` to `main`/`master` and manual `workflow_dispatch`:
1. Checkout repository.
2. Install Ubuntu system libs (`xvfb`, `libegl1`, `libgl1`, `libxkbcommon-x11-0`, `libxcb-cursor0`, `libdbus-1-3`, `fontconfig`, `fonts-liberation`, `fonts-dejavu`).
3. Set up Python 3.13 with pip caching.
4. Install `requirements.txt`.
5. Run environment check (`pymupdf`, `PySide6`, `app.core` imports).
6. Run `python -m pytest -v` under `QT_QPA_PLATFORM=offscreen` and `xvfb-run` readiness.
7. Run `app.main --check` smoke probe.

### Planned (M3–M5)
- Full headless `xvfb-run` GUI test suite (`tests/test_gui_app.py`).
- PyInstaller Linux binary build (`Personal-PDF-Suite-Linux`).
- AppImage packaging & artifact upload (`Personal-PDF-Suite-Linux-x86_64.AppImage`).
- Optional `archlinux:latest` container verification job for `PKGBUILD`.

## Local Laptop Quick Check Commands

On Windows PowerShell 5.1 laptop:
```powershell
python -m compileall -q app tests
python -m pytest -v tests/test_core_engine.py
python -m app.main --check
```

On a Linux laptop:
```bash
python3 -m compileall -q app tests
pytest -v tests/test_core_engine.py
python3 -m app.main --check
```
