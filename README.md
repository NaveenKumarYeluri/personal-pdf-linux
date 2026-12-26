# Personal PDF Suite — Linux Edition

Native Linux desktop PDF viewer and editor engineered for **Arch Linux** and major Linux distributions using **Python 3.13 + PySide6 (Qt 6) + PyMuPDF (MuPDF)**.

This repository is the **Linux feature-parity port** of [Personal PDF Suite — Windows Edition](https://github.com/NaveenKumarYeluri/personal-pdf-windows). Every feature and bug fix tracked in the Windows edition is mirrored here with Linux-native font discovery (`fontconfig`), XDG paths, Wayland/X11 compatibility, CUPS printing, and GitHub Actions packaging.

## Documentation Map

Start here depending on your role:

| Document | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Primary onboarding guide for AI agents (read order, module map, invariants, rules) |
| [CLAUDE.md](CLAUDE.md) | Quick entrypoint referencing `AGENTS.md` |
| [docs/MILESTONES.md](docs/MILESTONES.md) | Phased delivery roadmap from core parity to Arch/AppImage release |
| [docs/BUGS.md](docs/BUGS.md) | Linux bug tracker & Windows upstream bug port status |
| [docs/WINDOWS_PARITY.md](docs/WINDOWS_PARITY.md) | Side-by-side feature matrix linked to Windows commits & modules |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Module design, Windows-to-Linux adaptation layer, invariants |
| [docs/GIT_AND_PRIVACY.md](docs/GIT_AND_PRIVACY.md) | Small-commit convention, branch/history hygiene, Indian sample naming, no-personal-data rules |
| [docs/CI_AND_BUILDS.md](docs/CI_AND_BUILDS.md) | GitHub Actions-first build strategy & light local laptop checks |
| [BACKLOG.md](BACKLOG.md) | Active session queue of next small tasks |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contributor checklist |

## Build & Run Policy

- **Application builds & packaging** (`.AppImage`, Arch `PKGBUILD`, full Xvfb GUI test matrix) run **exclusively in GitHub Actions** ([.github/workflows/build-linux.yml](.github/workflows/build-linux.yml)).
- **Light development checks** (unit tests, syntax checks, targeted offscreen Qt tests) can run on a laptop:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows dev laptop: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v tests/test_core_engine.py
```

## Privacy & Naming Conventions

- **Zero personal data in git**: Never commit real PDFs, scanned signatures, local absolute user paths, tokens, or emails. See [docs/GIT_AND_PRIVACY.md](docs/GIT_AND_PRIVACY.md).
- **Synthetic fixtures & examples**: Generate test assets programmatically and use **Indian names** (e.g., *Aarav Sharma*, *Priya Nair*, *Rohan Verma*, *Ananya Iyer*, *Vikram Patel*) in sample documents, tests, and documentation.
