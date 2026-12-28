# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onedir spec for Personal PDF Suite — Linux Edition.

Build from the repository root:
    pyinstaller --noconfirm --clean personal-pdf-suite.spec

The onedir layout (dist/personal-pdf-suite/personal-pdf-suite + _internal/) is
used by both the portable AppImage and the Arch Linux PKGBUILD workflow.
"""

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

datas = [
    ("assets", "assets"),
] + collect_data_files("pymupdf")
binaries = collect_dynamic_libs("pymupdf")

a = Analysis(
    ["app/main.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=[
        "pymupdf",
        "PIL",
        "numpy",
        "shiboken6",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "IPython",
        "matplotlib",
        "pandas",
        "scipy",
        "tkinter",
        "pytest",
        "playwright",
        "pyarrow",
        "polars",
        "SQLAlchemy",
        "onnxruntime",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="personal-pdf-suite",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon="assets/app-icon.png",
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="personal-pdf-suite",
)
