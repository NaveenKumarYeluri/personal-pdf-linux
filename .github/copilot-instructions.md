# Copilot Instructions

Read `AGENTS.md` first for the low-token module map, Linux architecture invariants, light local test commands, and upstream Windows reference (`personal-pdf-windows`).
Use `docs/MILESTONES.md` as the single tracker for tasks, Windows parity, `MS-001`..`MS-032` features, and bugs.

Rules:
- Make small, single-purpose commits backed by unit tests.
- Never commit personal data, real signatures, or local user paths.
- Use fictional Indian names in sample data, docs, and tests.
- Rely on GitHub Actions (`archlinux:latest`) for full builds, tests, and packaging; keep local checks light.
