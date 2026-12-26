# Contributing to Personal PDF Suite (Linux Edition)

Thank you for contributing! Whether you are a human contributor or an AI coding agent, follow these short steps:

1. **Read onboarding docs**: Start with [AGENTS.md](AGENTS.md) and [BACKLOG.md](BACKLOG.md).
2. **Pick one small item**: Reference its ID (`LNX-xxx`, `LNX-BUG-xxx`, or upstream Windows `FEAT-xxx`/`BUG-xxx`).
3. **Follow the parity guide**: Check [docs/WINDOWS_PARITY.md](docs/WINDOWS_PARITY.md) before porting from `personal-pdf-windows` so Linux adaptations (fonts, XDG, CUPS, branding) stay consistent.
4. **Respect privacy & naming**:
   - No real PDFs, personal signatures, tokens, emails, or personal absolute paths.
   - Generate test fixtures programmatically using fictional **Indian names** (see [docs/GIT_AND_PRIVACY.md](docs/GIT_AND_PRIVACY.md)).
5. **Test lightly on Arch Linux**: Run `pytest -v tests/test_core_engine.py` and `python -m compileall -q app tests`. Leave full builds & packaging to **GitHub Actions (`archlinux:latest`)**.
6. **Commit small & clean**: One logical change per commit using Conventional Commits (`feat(scope): ...`, `fix(scope): ...`, `test(scope): ...`, `docs(scope): ...`).
7. **Update trackers**: Update [BACKLOG.md](BACKLOG.md), [docs/BUGS.md](docs/BUGS.md), and [docs/WINDOWS_PARITY.md](docs/WINDOWS_PARITY.md) with commit hashes.
