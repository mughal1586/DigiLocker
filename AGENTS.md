# AGENTS.md — Secure Digital Locker (D5)

This file is the operating guide for ANY AI model/agent working in this repository (OpenCode or otherwise).
Read this file fully before making changes.

## 1) Project identity
- **Project:** Secure Digital Locker & Document Management System (DigiLocker) — Semester Project D5 (Implementation).
- **Course:** Secure Software Design & Development (SSDD), Riphah International University.
- **Owner/implementer:** Muhammad Sagheer. Built with AI assistance through OpenCode (multiple models).
- **Goal:** a working, demo-able, secure web application that implements the D1 requirements, D2 use/misuse cases, and D3 DFD design.
- **Quality bar:** production-grade security and engineering discipline for a real web application, with a modern web-app UI (desktop-first, responsive).

## 2) Read before you work
1. `docs/DECISIONS.md` — locked stack/structure decisions (do not re-litigate unless asked).
2. `docs/BUILD-PLAN.md` — module order, scope, and definition of done.
3. `docs/TRACEABILITY.md` — D1/D2/D3 requirement <-> code <-> test mapping.
4. `docs/AI-BUILD-GUIDE.md` — how to work in AI-model handoffs.

## 3) Non-negotiable rules
- **Do not break working features.** Run tests before/after changes.
- **Do not guess requirements.** If a D1 requirement is unclear, follow the safest secure default and note it in `docs/TRACEABILITY.md` (D1 may be updated).
- **Security is not optional.** Every feature must satisfy its mapped SRs and defend its mapped MCs.
- **Small, verifiable changes.** One module/slice at a time. Keep commits logical.
- **No secrets in git.** Never commit `.env`, `db.sqlite3`, `media/` contents, keys, tokens.
- **Keep the repo clean.** No random scratch files. Put notes in `docs/`.

## 4) Stack (locked)
- Python 3 + Django 5.2 (LTS) + SQLite (dev) + Django templates.
- UI: Tailwind CSS (modern web-app UI) + Alpine.js (light interactivity) + HTMX where useful; Lucide/Heroicons-style SVG icons.
- Theme: dark and light mode. **Dark mode is the default**; user can toggle and preference is persisted.
- Security libs: `argon2-cffi`, `cryptography` (Fernet file encryption at rest), `pyotp`+`qrcode` (TOTP MFA), Django auth/sessions/CSRF/ORM.
- Tests: `pytest` + `pytest-django` + `model-bakery`.

## 5) Architecture & module map (1:1 with D1/D2/D3)
Each module is a Django app under `apps/` and maps to D1 module, D2 UCs/MCs, D3 process/store:

| App | D1 | D3 Process | D3 Stores | Core responsibility |
|---|---|---|---|---|
| `accounts` | M1 User & Profile Mgmt | P1 | D1 Credentials, D2 Sessions, D3 Recovery Tokens, D4 Profiles | register/login/logout, MFA, profile, password change/reset, sessions, deactivation |
| `dashboard` | M2 User Dashboard | P2 | reads D4-D13 | aggregated overview, recent activity, stats |
| `lockers` | M3 Digital Locker Mgmt | P3 | D5 Lockers | locker CRUD, metadata, organization |
| `documents` | M4 Document Mgmt | P4 | D6 Document Metadata, D7 Encrypted Files | upload/download/preview/delete, validation, encryption at rest |
| `sharing` | M5 Sharing & Permission Mgmt | P5 | D8 Sharing Permissions | share/revoke, roles (view/download/edit), object-level authz |
| `temporary_access` | M6 Temporary Access Mgmt | P6 | D11 Temporary Grants | time/usage-limited grants, expiry enforcement |
| `contacts` | M7 Friends & Groups | P7 | D12 Friends/Groups | contacts, groups, membership |
| `links` | M8 Secure Sharing Links | P8 | D13 Sharing Links | tokenized links, password, expiry, revoke, link access |
| `notifications` | M9 Notifications & Alerts | P9 | D9 Notifications | in-app alerts, security events, console-email demo |
| `audit` | M10 Audit Logs & Access | P10 | D10 Audit Logs | append-only audit trail, access history, tamper-evident hash chain |

Cross-cutting: `config/` (settings/urls), `templates/` (base + components), `static/`, `tests/`.

## 6) Security rules (must follow)
- **Custom User model** is set before first migration (`accounts.User`, extends `AbstractUser`).
- **AuthN:** Django auth; passwords hashed with Argon2/PBKDF2 (strong hasher); MFA via TOTP for sensitive actions/login as designed.
- **AuthZ (critical):** every object view checks ownership or an explicit valid share/grant/link. Never rely on “logged in” alone. Prevent IDOR by scoping queries to the requesting user.
- **CSRF:** keep Django CSRF middleware enabled; all mutating forms POST with CSRF token.
- **XSS:** rely on Django template auto-escaping; never mark untrusted content safe.
- **SQLi:** use ORM/parameterized queries only; no raw SQL with string interpolation.
- **Uploads (M4):** allowlist extensions/MIME, enforce size limit, randomize stored names, store outside static, encrypt at rest, never execute/serve unsafely.
- **Secure links (M8):** high-entropy tokens (`secrets`), optional password hash, expiry/max-uses/revocation checks, rate-limit access attempts.
- **Audit (M10):** log auth, share, access, admin, and security-relevant events; records append-only; include actor, action, target, IP, timestamp, result; hash-chain for tamper evidence.
- **Sessions:** secure cookie settings, logout invalidates session, session expiry/rotation as appropriate.
- **Secrets/config:** from `.env`; DEBUG off-ready; `ALLOWED_HOSTS` set; secure headers for production profile.
- **Errors:** no stack traces/sensitive internals to users.

## 7) UI rules (modern web app)
- Web-first responsive layout; works well on desktop and remains usable on smaller screens.
- App shell: sidebar navigation + top bar + content area, with clear sections (Dashboard, Lockers, Shared, Links, Alerts, Profile).
- Clean modern look: generous spacing, rounded cards, clear typography, subtle shadows, consistent color system, obvious primary actions.
- Accessible: labels, focus states, contrast, keyboard-friendly forms, clear error/empty states.
- States for every screen: loading/empty/error/success.
- Dark mode is default; light mode must also look intentional (not broken/inverted). Use a coherent design system (Tailwind utility classes / components).

## 8) How to work (for AI model handoffs)
- Read the relevant D1/D2/D3 rows in `docs/TRACEABILITY.md` before coding a module.
- Implement vertical slices: model -> migration -> service/view -> template -> URL -> tests -> traceability update.
- After changes: run `python manage.py check` and `pytest` (or the module's tests). Do not claim done if tests/checks were not run.
- Update `docs/TRACEABILITY.md` status and note any assumption.
- Prefer Django built-ins; add dependencies only when justified.

## 9) Definition of done (per feature)
- Mapped D1 FR/SR and D2 UC/MC addressed.
- Authz enforced (including IDOR check).
- Validation + error handling present.
- UI is web-first, consistent, and supports dark (default) + light mode.
- Tests added/updated and passing.
- Traceability row updated.

## 10) Commands (reference)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set SECRET_KEY and FILE_ENCRYPTION_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
pytest
python manage.py check
```
