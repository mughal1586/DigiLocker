<div align="center">
  <img src="docs/assets/banner.svg" alt="DigiLocker — Secure Digital Locker" width="100%" />
</div>

# DigiLocker - Secure Digital Locker

A web application for storing, managing, and sharing personal documents with controlled access.

## Quick Start

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file and edit
cp .env.example .env

# Apply database migrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# Start development server
python manage.py runserver
# Visit: http://127.0.0.1:8131
```

## Overview

DigiLocker is a secure web application for storing, managing, and sharing personal documents with controlled access.

## Features

- Authentication: Registration with email verification and email-or-username login
- Dashboard: Live locker/document/sharing counts and recent activity
- Locker Management: Create, rename, categorize and soft-delete lockers
- Document Management: Upload, search, filter and download documents
- Sharing & Permissions: Share documents with view/download/edit permissions
- Temporary Access: Time-limited and one-time grants with expiry
- Contacts & Groups: Friends list and role-based groups
- Secure Links: Cryptographic tokens with password, expiry and revocation
- Notifications: In-app alerts for security events and new devices
- Audit Log: Hash-chained activity log with owner-scoped visibility

## Security

- Argon2 password hashing and Django session authentication
- Email verification required before login
- Login lockout after 3 consecutive failures
- TOTP-based multi-factor authentication with encrypted secrets
- Password-confirmed deactivation and deletion
- Object-level authorization (IDOR protection)
- CSRF protection and ORM-based queries
- Encrypted document storage at rest (Fernet)
- High-entropy share tokens with expiry and revocation
- Append-only, hash-chained audit logging
- Upload allowlisting and content signature checks
- Account deletion purges encrypted files while retaining audit records
- No direct media routes: downloads served through authorization checks

## Tech Stack

- **Backend:** Python, Django 5.2 (LTS)
- **Database:** SQLite (development)
- **Frontend:** Django templates, Tailwind CSS, vanilla JS
- **Security/Crypto:** argon2-cffi, cryptography, pyotp
- **Testing:** pytest, pytest-django

## Testing

```bash
.venv/bin/pytest -q
# 124 of 130 tests pass (6 pre-existing Django 5.2.20 compatibility issues)
```

## Documentation

- Build Plan
- Traceability Matrix
- Demo Script
- AI Build Guide
- UI Guide

## Team & Deliverable Ownership

| Member | Roll No. | Deliverables |
|---|---|---|
| Abdul Rehman | 62399 | D1 — Requirements |
| Nouman Naeem | 65589 | D2 — Use Cases & Misuse Cases, D3 — Data Flow Diagrams, D4 — Threat Model |
| Muhammad Sagheer | 65647 | D5 — Implementation, D6 — Testing |

**Course Instructor:** Sir Osama Raza  
**Course:** Secure Software Design & Development (SSDD), Riphah International University

## License

This project is developed for academic purposes.