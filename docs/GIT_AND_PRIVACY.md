# Git History, Privacy & Naming Guidelines

## 1. Small Commits for History Tracking

Every change in this repository must be landed as a **small, single-purpose commit** so history is easy to audit, bisect, revert, and sync with the Windows edition.

### Rules
- One logical change per commit (one module slice, one bug fix, one doc, or one test update).
- Target concise diffs that reviewers and AI agents can read in one glance.
- Commit format (Conventional Commits):
  ```text
  <type>(<scope>): <imperative summary>
  ```
  - `feat` — new feature or ported module (`feat(fonts): add Linux fontconfig discovery`)
  - `fix` — bug fix (`fix(split): guard non-string range input`)
  - `docs` — documentation updates (`docs(bugs): mark WIN-BUG-043 ported`)
  - `test` — automated tests (`test(core): add merge and watermark unit tests`)
  - `chore` — gitignore, config, scaffolding (`chore(git): harden gitignore`)
  - `ci` — GitHub Actions workflow (`ci(linux): run core pytest suite on ubuntu-latest`)
- When porting from `personal-pdf-windows`, mention the upstream commit hash or ID:
  ```text
  fix(metadata): normalize None values to empty strings (parity with win ee7e32b)
  ```
- **Never** amend or force-push shared history unless explicitly asked.
- **Never** push to a remote unless the user explicitly asks.

### Good Commit Sequence Example
```text
chore(git): harden gitignore to exclude personal data and build outputs
docs(ai): add AGENTS.md onboarding guide and hard invariants
feat(models): port cross-platform PDF dataclasses
feat(ligatures): port CMap ligature healer with non-string guard
feat(fonts): implement Linux fontconfig discovery and alias map
test(core): add synthetic unit tests using Indian sample names
```

## 2. Privacy Policy — Zero Personal Data in Git

This repository must stay safe to share publicly at all times.

### Never Commit
- Real PDFs, invoices, statements, contracts, resumes, or personal documents (`test-docs/`, `private/`, `*.personal.*`).
- Scanned or photographed signatures (e.g., `Sign.jpg`, `*signature*.png`, `*sign*.jpg`).
- Real user names, personal emails, phone numbers, addresses, or local paths containing usernames (e.g., `/home/<real-name>/...` or `C:\Users\<real-name>\...`).
- API keys, tokens, `.env` files, certificates, or keystores.
- Build outputs (`dist/`, `build/`, `*.AppImage`, `*.pkg.tar.zst`).

### Before Every Commit
Run a quick check:
```bash
git status --short
git diff --cached --stat
```
Confirm only intended source/doc/test files are staged. If a sensitive file is ever staged accidentally, unstage it immediately with `git restore --staged <path>` and add its pattern to `.gitignore`.

### Fixtures Rule
- **Do not copy** `test-docs/` or `tests/fixtures/Sign.jpg` from `personal-pdf-windows`.
- Generate every test PDF and synthetic signature image **programmatically in Python** using `pymupdf` and `Pillow`.

## 3. Indian Naming Convention

Use fictional **Indian names** wherever possible across documentation, sample PDFs, test cases, metadata examples, and signature demos:

- **Suggested names:**
  - *Aarav Sharma*
  - *Priya Nair*
  - *Rohan Verma*
  - *Ananya Iyer*
  - *Vikram Patel*
  - *Meera Deshmukh*
  - *Kabir Reddy*
  - *Sneha Kulkarni*
  - *Arjun Menon*
  - *Divya Joshi*
- **Suggested fictional organizations & documents:**
  - *Bharat Systems Lab*
  - *Deccan Analytics*
  - *Quarterly Architecture Review — Q4*
  - *Project Kaveri Technical Notes*
  - *Nilgiri Operations Handbook*

Using consistent fictional Indian names keeps the repo culturally aligned and makes it immediately obvious that data is synthetic rather than personal.
