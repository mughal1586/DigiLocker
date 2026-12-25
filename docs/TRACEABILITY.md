# Traceability Matrix (D1/D2/D3 -> Code -> Tests)

Status legend: `TODO` | `IN_PROGRESS` | `DONE` | `BLOCKED` | `N/A`

> D1 may be updated. Reconcile this file against the final D1 before coding affected modules.

## Module map

| Module | App | D3 Process | D3 Stores | D2 UCs | D2 MCs | Status |
|---|---|---|---|---|---|---|
| M1 User & Profile Mgmt | `apps/accounts` | P1 | D1,D2,D3,D4 | UC-01..UC-08 | MC (M1 set) | TODO |
| M2 User Dashboard | `apps/dashboard` | P2 | reads D4-D13 | UC-09..UC-11 | MC (M2 set) | TODO |
| M3 Digital Locker Mgmt | `apps/lockers` | P3 | D5 | UC-12..UC-16 | MC (M3 set) | TODO |
| M4 Document Mgmt | `apps/documents` | P4 | D6,D7 | UC-17..UC-22 | MC (M4 set) | TODO |
| M5 Sharing & Permission Mgmt | `apps/sharing` | P5 | D8 | UC-23..UC-28 | MC (M5 set) | TODO |
| M6 Temporary Access Mgmt | `apps/temporary_access` | P6 | D11 | UC-29..UC-34 | MC (M6 set) | TODO |
| M7 Friends & Groups | `apps/contacts` | P7 | D12 | UC-35..UC-39 | MC (M7 set) | TODO |
| M8 Secure Sharing Links | `apps/links` | P8 | D13 | UC-40..UC-44 | MC (M8 set) | TODO |
| M9 Notifications & Alerts | `apps/notifications` | P9 | D9 | UC-45..UC-49 | MC (M9 set) | TODO |
| M10 Audit Logs & Access | `apps/audit` | P10 | D10 | UC-50..UC-54 | MC (M10 set) | TODO |

## Detailed rows (fill as built)

| ID | Type | Module | Requirement / Case | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|---|---|
| M1-FR01 | FR | M1 | User registration |  |  | TODO |  |
| M1-FR02 | FR | M1 | User login |  |  | TODO |  |
| M1-FR03 | FR | M1 | View/update profile |  |  | TODO |  |
| M1-FR04 | FR | M1 | Change password |  |  | TODO |  |
| M1-FR05 | FR | M1 | Password recovery |  |  | TODO |  |
| M1-SR01 | SR | M1 | Password hashing / secure credential storage |  |  | TODO | Argon2/PBKDF2 |
| M1-SR02 | SR | M1 | Secure session/auth |  |  | TODO |  |
| M1-SR03 | SR | M1 | MFA / strong auth control |  |  | TODO | confirm against final D1 |
| M1-SR04 | SR | M1 | Secure reset token / recovery |  |  | TODO |  |
| M1-SR05 | SR | M1 | Account deactivation/session control |  |  | TODO |  |
| M4-FRxx | FR | M4 | Upload/download/preview/delete documents |  |  | TODO | expand per final D1 |
| M4-SRxx | SR | M4 | File validation + encryption at rest + safe access |  |  | TODO | expand per final D1 |
| M5-FRxx | FR | M5 | Share/revoke permissions |  |  | TODO |  |
| M5-SR01 | SR | M5 | Only authorized users can share documents/lockers |  |  | TODO |  |
| M5-SR02 | SR | M5 | Least privilege when granting permissions |  |  | TODO |  |
| M5-SR04 | SR | M5 | Access revoked immediately after permission removal |  |  | TODO | (M5-SR03 not present in updated D1) |
| M8-FRxx | FR | M8 | Secure sharing links |  |  | TODO |  |
| M8-SRxx | SR | M8 | Token entropy/expiry/revocation/abuse resistance |  |  | TODO |  |
| M10-FRxx | FR | M10 | Audit logs / access history |  |  | TODO |  |
| M10-SRxx | SR | M10 | Tamper-evident logging / monitoring |  |  | TODO |  |

## Misuse-case defense checklist (fill from D2)

| MC ID | Threat | Target module | Mitigation in code | Test | Status |
|---|---|---|---|---|---|
| MC-01 | Unauthorized sharing/access (per D2) | M5 |  |  | TODO |
| MC-.. | ... | ... |  |  | TODO |

## Notes
- D1 source (updated D1, Dec 25 2026): 118 requirements total (51 FR, 27 NFR, 40 SR) across M1–M10.
- Changes vs earlier draft: M2 NFR now 2 (removed M2-NFR03), M8 NFR now 2 (removed M8-NFR03), M5 SR now 3 (M5-SR03 removed; M5-SR04 retained).
- D2 source: 54 UCs (UC-01..UC-54), 40 MCs (MC-01..MC-40).
- D3 source: P1–P10, D1–D13, E1–E4, TB1–TB5.
- Expand this file to row-per-requirement during D5 build.
