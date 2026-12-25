# Secure Digital Locker (DigiLocker)

A secure web application for storing, managing, and sharing personal documents with controlled access, expiring links, and audit logging.

Built as the **D5 (Implementation)** deliverable for **Secure Software Design & Development (SSDD)** at Riphah International University.

## Overview

DigiLocker lets users keep documents in private lockers, share them with granular permissions, generate secure time-limited links, and track activity through audit logs. The system is designed around the security requirements defined in D1–D4 (SRS, use/misuse cases, DFDs, and threat model).

The application is built as a modern web app with **dark mode (default)** and light mode support.

## Features

- **Authentication & Profile (M1)** — Registration, login/logout, TOTP MFA, profile management, password change/reset, session management
- **Dashboard (M2)** — Overview of lockers, recent documents, shares, and alerts
- **Locker Management (M3)** — Create, rename, organize, and delete document lockers
- **Document Management (M4)** — Upload, download, preview, and delete documents with validation and encryption at rest
- **Sharing & Permissions (M5)** — Share documents/lockers with view/download permissions and revoke access
- **Temporary Access (M6)** — Time-limited and usage-limited access grants with automatic expiry
- **Contacts & Groups (M7)** — Manage contacts and groups for easier sharing
- **Secure Links (M8)** — Tokenized share links with optional password, expiry, and revocation
- **Notifications (M9)** — In-app security and activity alerts
- **Audit Log (M10)** — Tamper-evident history of security-relevant actions

## Security

- Argon2 password hashing and Django session authentication
- TOTP-based multi-factor authentication
- Object-level authorization on every resource (IDOR protection)
- CSRF protection, ORM-based queries, and safe template rendering
- Encrypted document storage at rest (Fernet)
- High-entropy share tokens with expiry, max-use limits, and revocation
- Append-only audit logging with integrity checks
- Upload allowlisting, size limits, and randomized storage names

## Tech Stack

- **Backend:** Python, Django 5.2 (LTS)
- **Database:** SQLite (development)
- **Frontend:** Django templates, Tailwind CSS, Alpine.js (web-app UI, dark/light theme)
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

Set the required values in `.env` (`DJANGO_SECRET_KEY`, `FILE_ENCRYPTION_KEY`), then run:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

## Testing

```bash
pytest
```

## Documentation

- [Build Plan](docs/BUILD-PLAN.md)
- [Traceability Matrix](docs/TRACEABILITY.md)
- [AI Build Guide](docs/AI-BUILD-GUIDE.md)
- [UI Guide](docs/UI-GUIDE.md)
- [Deliverables (D1–D4)](docs/deliverables/)

## Team

- Abdul Rehman (62399)
- Nouman Naeem (65589)
- Muhammad Sagheer (65647)

**Course Instructor:** Sir Osama Raza  
**Course:** Secure Software Design & Development (SSDD), Riphah International University

## License

This project is developed for academic purposes.
