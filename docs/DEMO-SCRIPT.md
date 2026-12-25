# D5 Demo Script (prepare before submission)

## Setup
- Server running locally
- Fresh demo DB (or clean demo user)
- 2 browser profiles/windows: Owner and Recipient/Visitor

## Flow (maps to modules)
1. **M1** — Register -> login -> show MFA setup/verify -> profile -> logout/login.
2. **M3** — Create locker (e.g. "Personal IDs"), edit, show list.
3. **M4** — Upload a document -> show stored/encrypted entry -> download/preview -> delete (confirm).
4. **M5** — Share locker/document with another user (view/download) -> login as recipient -> access granted.
5. **M6/M8** — Create secure share link (expiry / password) -> open in incognito as visitor -> access works -> revoke/expire -> access denied.
6. **M10** — Show audit log/access history for the actions above.
7. **Security proof** — demonstrate denied access (wrong user/IDOR attempt, expired link, invalid token) and validation (bad upload).

## What to explain (learning/presentation)
- Where each D1 SR is enforced (code location).
- Which D2 misuse case is blocked by each control.
- How D3 flow maps (e.g., upload -> validation -> encrypt -> store D7 + metadata D6 + audit D10).
