# D5 Build Plan — Secure Digital Locker

## Objective
Build a secure, demo-able web application implementing DigiLocker (D1–D4), ready for D5 submission and D6 testing.

## Build order (dependency-first)
Build in vertical slices. Do not start a dependent module before its dependency works.

| Phase | Module | Depends on | Key D2 UCs (summary) | Key security focus |
|---:|---|---|---|---|
| 0 | Foundation | — | — | custom user model, settings, `.env`, base UI shell, auth wiring |
| 1 | M1 Accounts (`accounts`) | 0 | UC-01..UC-08 | hashing, MFA, session, reset tokens, lockout/rate limit |
| 2 | M3 Lockers (`lockers`) | 1 | UC-12..UC-16 | ownership authz, IDOR |
| 3 | M4 Documents (`documents`) | 2 | UC-17..UC-22 | upload validation, encryption at rest, safe download/preview |
| 4 | M10 Audit (`audit`) | 1 | UC-50..UC-54 | append-only log, tamper evidence, actor/IP/timestamp |
| 5 | M5 Sharing (`sharing`) | 3,4 | UC-23..UC-28 | object-level permission checks, least privilege, revoke |
| 6 | M6 Temporary access (`temporary_access`) | 5 | UC-29..UC-34 | expiry, usage limits, server-side enforcement |
| 7 | M8 Secure links (`links`) | 3,4 | UC-40..UC-44 | unguessable token, expiry/revoke/password, abuse resistance |
| 8 | M7 Contacts/Groups (`contacts`) | 1 | UC-35..UC-39 | ownership, safe sharing targets |
| 9 | M2 Dashboard (`dashboard`) | 2-8 | UC-09..UC-11 | authz on aggregated data (no leakage) |
| 10 | M9 Notifications (`notifications`) | 4,5,6,8 | UC-45..UC-49 | security alerts, no sensitive data leakage |
| 11 | Hardening + D6 prep | all | all mapped MCs | tests, checks, demo script, traceability complete |

**Build status (D5 complete):** Phases 0–11 implemented. All 118 D1 requirements are mapped to code and tests in `docs/TRACEABILITY.md`; test suite passes (99 tests). D6 testing remains.

> If time is tight, the minimum defensible demo = **M1 + M3 + M4 + M5 + M8 + M10** (auth, encrypted docs, sharing, secure link, audit trail).

## Per-module vertical slice checklist
For each module:
- [x] Model(s) + migration
- [x] Admin registration (where useful)
- [x] Forms/serializers + validation
- [x] Views (queryset scoped to user / permission checked)
- [x] URLs
- [x] Templates (web-first, dark/light, states: empty/error/success)
- [x] Audit events emitted
- [x] Tests (happy path + authz denial + key abuse case)
- [x] `docs/TRACEABILITY.md` updated
- [x] `python manage.py check` + `pytest` pass

## UI standard (must hold for every screen)
- Web-first responsive layout (desktop primary, usable on smaller screens).
- App shell with navigation: Dashboard, Lockers, Shared, Links, Alerts, Profile.
- Dark mode default; light mode supported with a clear toggle and persisted preference.
- Modern visual language: clean type, spacing, rounded cards, soft elevation, consistent primary/neutral/danger colors.
- Real states: loading, empty, validation error, permission denied, success.
- Forms: clear labels, inline errors, confirm destructive actions.
- No raw default Django admin look for end-user pages.

## Security standard (must hold for every feature)
- Auth required by default; explicit anonymous allowlist only for valid share-link access.
- Object-level authorization on every read/write/download.
- All mutations via POST + CSRF.
- Input validated server-side.
- Files validated, stored randomly named, encrypted at rest.
- Security-relevant actions audited.
- No secrets/debug leakage.

## D6 testing prep (built in from day 1)
- `pytest` + `pytest-django` configured in `pytest.ini` / `pyproject`.
- Test per app: models, views, permissions/IDOR, validation, key flows.
- Manual test cases: one per critical UC + one per critical MC.
- Security checks: IDOR, CSRF, upload abuse, expired/revoked link, unauthorized download, audit record created.

## Demo script (to prepare at end)
1. Register/login (+ MFA) — M1
2. Create locker, upload encrypted doc, download — M3/M4
3. Share with permission, recipient access — M5
4. Create expiring secure link, open as visitor, revoke — M8/M6
5. Show audit log entries for above — M10
6. Show denied unauthorized access attempt (IDOR/expired link) — security proof
