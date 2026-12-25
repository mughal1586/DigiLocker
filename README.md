<div align="center">
  <img src="docs/assets/banner.svg" alt="DigiLocker — Secure Digital Locker" width="100%" />

  <p><strong>A safer home for your important documents.</strong></p>

  <p>
    <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white" />
    <img alt="Django" src="https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white" />
    <img alt="Tests" src="https://img.shields.io/badge/tests-99%20passing-2ea44f?style=flat-square" />
    <img alt="Security" src="https://img.shields.io/badge/security-encrypted%20at%20rest-0f766e?style=flat-square" />
  </p>
</div>

# Secure Digital Locker (DigiLocker)

A secure web application for storing, managing, and sharing personal documents with controlled access, expiring links, and audit logging.

Built as the **D5 (Implementation)** deliverable for **Secure Software Design & Development (SSDD)** at Riphah International University.

## Overview

DigiLocker lets users keep documents in private lockers, share them with granular permissions, generate secure time-limited links, and track activity through audit logs. The system is designed around the security requirements defined in D1–D4 (SRS, use/misuse cases, DFDs, and threat model).

The application is built as a modern web app with **dark mode (default)** and light mode support.

## Features

- **Authentication & Profile (M1)** — Registration with name and email verification required before sign-in, email-or-username login, TOTP MFA with encrypted secrets and failed-code throttling, profile management, password change/reset, 3-attempt lockout, active session management, password-confirmed deactivation and account deletion
- **Dashboard (M2)** — Live locker/document/sharing counts, recent audit activity, unread notifications, security alerts, shared-by-me/shared-with-me lists, and items expiring soon
- **Locker Management (M3)** — Create, rename, categorize (Personal/Education/Work/Family), search and filter, soft-delete lockers with a 30-day owner-scoped trash and restore window
- **Document Management (M4)** — Upload with type/size/content validation, encrypted storage, integrity-checked preview and download, search/filter by name, type, category and upload date, soft-delete and restore
- **Sharing & Permissions (M5)** — Share documents or whole lockers with view, download, edit or re-share permissions; owner-side permission updates, immediate revocation, shared locker pages, and re-share chains invalidated when the source grant is revoked
- **Temporary Access (M6)** — Time-limited (1h/24h/7d/custom) and one-time grants with server-side expiry, revocation, clear denial messages, and expiry reminders
- **Contacts & Groups (M7)** — Friends list and role-based groups (owner/manager/member); group membership never grants document access
- **Secure Links (M8)** — Cryptographically random tokens with optional password, expiry, max uses (1 = one-time), instant revocation, and password attempt rate limiting
- **Notifications (M9)** — Immediate in-app notifications, customizable non-essential preferences, new-device and suspicious-login alerts, security emails to verified addresses
- **Audit Log (M10)** — Hash-chained, tamper-evident activity log with owner/staff-scoped visibility, filters by date/event/resource, and on-demand staff integrity verification

## Security

- Argon2 password hashing and Django session authentication
- Email verification required before login; email changes require re-verification, end all existing sessions, and resend requests are throttled
- Persistent login lockout after 3 consecutive failures (15-minute window)
- TOTP-based multi-factor authentication with Fernet-encrypted secrets, failed-code throttling, and current-password confirmation to disable
- Password-confirmed deactivation and deletion, plus active session listing and revocation from the profile page
- Object-level authorization on every resource (IDOR protection)
- CSRF protection, ORM-based queries, and safe template rendering
- Encrypted document storage at rest (Fernet) with SHA-256 integrity verification on every preview/download
- High-entropy share tokens with expiry, max-use limits, revocation, password hashing, and password brute-force throttling
- Append-only, hash-chained audit logging (covering actor, action, target, metadata, IP address, and user agent) with staff-accessible integrity verification; forwarding headers are trusted only when `TRUST_X_FORWARDED_FOR` is enabled
- Upload allowlisting, content signature checks, size limits, and randomized storage names
- Account deletion purges encrypted files and personal data while retaining audit records for compliance
- No direct media routes: downloads and previews are always served through authorization-checked views

## Tech Stack

- **Backend:** Python, Django 5.2 (LTS)
- **Database:** SQLite (development)
- **Frontend:** Django templates, Tailwind CSS, vanilla JS (web-app UI, dark/light theme)
- **Security/Crypto:** argon2-cffi, cryptography, pyotp
- **Testing:** pytest, pytest-django

## Project Structure

```text
.
├── apps/
│   ├── accounts/          # M1 - auth, profile, MFA
│   ├── dashboard/         # M2 - overview
│   ├── lockers/           # M3 - locker CRUD
│   ├── documents/         # M4 - file management + encryption
│   ├── sharing/           # M5 - permissions
│   ├── temporary_access/  # M6 - expiring grants
│   ├── contacts/          # M7 - friends/groups
│   ├── links/             # M8 - secure share links
│   ├── notifications/     # M9 - alerts
│   └── audit/             # M10 - audit log
├── config/                # Django settings/urls
├── docs/                  # plans, traceability, deliverable docs
├── static/                # CSS/JS/assets
├── templates/             # UI templates
├── tests/                 # test suites
├── manage.py
└── requirements.txt
```

## Getting Started

### Prerequisites

- Python 3.12+ (Python 3.14 supported)
- pip

### Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Set the required values in `.env` (`DJANGO_SECRET_KEY`, `FILE_ENCRYPTION_KEY`). `MFA_ENCRYPTION_KEY` is optional; if unset, MFA secrets are encrypted with a Fernet key derived from `DJANGO_SECRET_KEY`. Then run:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

For an HTTPS deployment set `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, and the `DJANGO_SECURE_SSL_REDIRECT`/`DJANGO_SECURE_HSTS_*` values from `.env.example`; the session and CSRF cookies are already `Secure` when `DJANGO_DEBUG=False`.

## Testing

```bash
.venv/bin/pytest -q
```

Current suite: **99 passing tests** covering M1–M10, including authorization denials, IDOR checks, lockout, MFA throttling, upload abuse, encryption/integrity tampering, expired/revoked access, rate limiting, audit visibility, and hash-chain tamper detection.

## Backup (development / demo)

- Database: back up `db.sqlite3` (stop the server or use SQLite's online backup API).
- Files: back up `media/documents/` together with the database; encrypted files are useless without `FILE_ENCRYPTION_KEY` in `.env`.
- Keep `.env` out of backups shared with others and never commit it to git.

## Documentation

- [D1 Requirements](docs/deliverables/D1-Requirements.md) — by Abdul Rehman
- [D2 Use Cases & Misuse Cases](docs/deliverables/D2-Use-Misuse-Cases.md), [D3 Data Flow Diagrams](docs/deliverables/D3-DFD.md), and [D4 Threat Model](docs/deliverables/D4-Threat-Model.md) — by Nouman Naeem
- D5 Implementation and D6 Testing — by Muhammad Sagheer
- [Build Plan](docs/BUILD-PLAN.md)
- [Traceability Matrix](docs/TRACEABILITY.md) — all 118 D1 requirements mapped to code and tests
- [D6 Test Plan](docs/D6-TEST-PLAN.md) — manual test cases and misuse-case verification checklist
- [Demo Script](docs/DEMO-SCRIPT.md) — end-to-end demo flow
- [AI Build Guide](docs/AI-BUILD-GUIDE.md)
- [UI Guide](docs/UI-GUIDE.md)
- [Deliverables (D1–D4)](docs/deliverables/)

## Team & Deliverable Ownership

| Member | Deliverables |
|---|---|
| Abdul Rehman | D1 — Requirements |
| Nouman Naeem | D2 — Use Cases & Misuse Cases, D3 — Data Flow Diagrams, D4 — Threat Model |
| Muhammad Sagheer | D5 — Implementation, D6 — Testing |

**Course Instructor:** Sir Osama Raza  
**Course:** Secure Software Design & Development (SSDD), Riphah International University

## License

This project is developed for academic purposes.
