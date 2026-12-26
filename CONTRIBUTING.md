# Contributing to Personal PDF Suite (Linux Edition)

Thank you for contributing! Whether you are a human contributor or an AI coding agent, follow these short steps:

1. **Read onboarding docs**: Start with [AGENTS.md](AGENTS.md) and [docs/MILESTONES.md](docs/MILESTONES.md).
2. **Pick one small item**: Follow the ordered phases in `docs/MILESTONES.md` and reference its ID (`LNX-xxx`, `MS-xxx`, `LNX-BUG-xxx`, or upstream Windows `FEAT-xxx`/`BUG-xxx`).
3. **Follow the architecture guide**: Check [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) when adapting Windows APIs (fonts, XDG, CUPS, branding).
4. **Respect privacy & naming**:
   - No real PDFs, personal signatures, tokens, emails, or personal absolute paths.
   - Generate test fixtures programmatically using fictional **Indian names** (see [docs/GIT_AND_PRIVACY.md](docs/GIT_AND_PRIVACY.md)).
5. **Test lightly on Arch Linux**: Run `pytest -v tests/test_core_engine.py` and `python -m compileall -q app tests`. Leave full builds & packaging to **GitHub Actions (`archlinux:latest`)**.
6. **Commit small & clean**: One logical change per commit using Conventional Commits (`feat(scope): ...`, `fix(scope): ...`, `test(scope): ...`, `docs(scope): ...`).
7. **Update the tracker**: Record completed IDs and commit hashes in [docs/MILESTONES.md](docs/MILESTONES.md).
