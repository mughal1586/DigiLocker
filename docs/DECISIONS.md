# D5 Decisions (locked)

Date locked: 2026-12-24
Owner: Muhammad Sagheer (65647)

## Product / scope
- **Deliverable:** D5 Implementation (D6 Testing follows later).
- **Product:** Secure Digital Locker & Document Management System (DigiLocker).
- **Form:** Web application (web-first). Designed and built as a modern web app UI (desktop-first layout with responsive support). No mobile-app framing for now.
- **Theme:** Dark and light mode supported. **Dark mode is the default.**
- **Scope:** All 10 modules (M1–M10) implemented at working basic level; security-depth on core path M1, M3, M4, M5, M8, M10.
- **Demo:** local (`python manage.py runserver`).

## Stack
- Python 3.14 + Django 5.2 LTS
- SQLite (dev/demo)
- Django templates + Tailwind CSS (modern web-app UI) + Alpine.js (light interactivity) + HTMX where useful
- Dark/light theme (dark default), theme preference persisted per user/browser
- argon2-cffi, cryptography (Fernet), pyotp, qrcode, Pillow
- pytest, pytest-django, model-bakery

## Repo / workflow
- Main project directory: `D5/secure-digital-locker/` (inside semester project folder for now; can be pushed as its own GitHub repo).
- GitHub: create repo on GitHub first, clone/add remote, then commit incrementally. Do NOT do a single “upload everything at end” dump.
- Suggested repo name: `secure-digital-locker` (private until submission, or as preferred).
- Branching: `main` stable + feature branches per module/slice.
- Commit style: `feat(accounts): ... (UC-01, M1-SR01)`, `fix(...)`, `test(...)`, `docs(...)`.

## Security baseline (day 1)
- Custom user model before first migration.
- Secrets in `.env` only; `.env.example` committed.
- Argon2 hasher, CSRF on, ORM only, template escaping on.
- Object-level authz on every resource (IDOR prevention).
- Encrypted file storage at rest.
- Audit logging wired early.
- Upload allowlist + size limit + randomized storage names.

## AI-build rule
- Built by multiple AI models via OpenCode. Every change must be traceable (see `TRACEABILITY.md`), testable, and small.
- The human owner (Sagheer) reviews, runs, and understands each slice for presentation.

## Open items (confirm before/at day 1)
- [ ] GitHub repo created + `gh auth login` done
- [ ] `git config --global user.name/email` set
- [ ] Final D1 version confirmed (D1 may be updated)
- [ ] Confirm repo visibility (private/public)
- [ ] Confirm whether to copy D1–D4 PDFs into `docs/`
