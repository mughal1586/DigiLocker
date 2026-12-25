# D5/D6 Demo Script

## Setup (local only — never commit credentials or the database)
- Activate the virtualenv and run `python manage.py runserver`.
- Create a local superuser with `python manage.py createsuperuser` (superusers are auto-verified), or register two accounts and verify them via the console email links.
- Prepare two verified local accounts: **Owner** and **Recipient**. Keep a third browser profile/incognito window for the public visitor.
- Optional: reset a throwaway database with `python manage.py migrate` before the demo. `db.sqlite3`, `.env`, and `media/` are gitignored.

## Flow (maps to modules and UCs)
1. **M1 auth (UC-01/02/03/04/05/06/07/08)**
   - Register a new account; show that login is blocked until the email verification link is opened.
   - Sign in with email or username; enable TOTP MFA and sign in with a code.
   - Update the profile, show active sessions and revoke another session, demonstrate the 3-attempt lockout and password change/reset screens.
   - Explain account deactivation and deletion (password-confirmed; deletion purges encrypted files but keeps audit records).
2. **M2 dashboard (UC-09..13)** — Show counts, recent audit activity, unread notifications, security alerts, shared-by-me/shared-with-me lists, and items expiring soon.
3. **M3 lockers (UC-14..18)** — Create lockers with different categories (Personal/Education/Work/Family), search/filter, rename, delete one and restore it from Trash within the 30-day window.
4. **M4 documents (UC-19..24)** — Upload a document; show validation messages for a bad file; preview and download the valid file; search/filter by type/category/date; delete and restore it from Trash. Mention encryption at rest and SHA-256 integrity checks.
5. **M5 sharing (UC-25..30)** — Share a document and a whole locker with the Recipient at different permissions; show the recipient's shared items/locker view; modify the permission; revoke and show immediate denial. If using re-share, show the re-share chain and revoke the source grant.
6. **M6 temporary access (UC-31..34)** — Grant a 1-hour or one-time document/locker grant; show expiry/status; open as Recipient, then show the denial message after use/expiry; revoke before expiry.
7. **M7 friends/groups (UC-35..39)** — Add/remove a friend; create a group; add a member as owner; show that non-members get 404 and group membership grants no document access.
8. **M8 secure links (UC-40..44)** — Create an expiring password-protected link (max uses 1 for one-time); open in incognito, enter password, download; show wrong-password throttling after 5 attempts; revoke and show denial.
9. **M9 notifications (UC-45..49)** — Show immediate in-app notifications for a share, document download, new-device sign-in, and security setting change; open Preferences and show non-essential alerts can be disabled but security alerts remain.
10. **M10 audit (UC-50..54)** — Show login history, document activity, permission changes; filter by date/event type/resource; run "Verify log integrity" and show hash-chain tamper detection.
11. **Security proof (misuse cases)** — demonstrate denied access for wrong user/IDOR (other user's locker/document/link), invalid upload content, expired/revoked/one-use grants, lockout after 3 failures, and audit hash-chain failure after tampering.

## What to explain (learning/presentation)
- Where each D1 SR is enforced (code location).
- Which D2 misuse case is blocked by each control.
- How D3 flow maps (e.g., upload -> validation -> encrypt -> store D7 + metadata D6 + audit D10).
