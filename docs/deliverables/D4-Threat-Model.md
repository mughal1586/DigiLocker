# D4 — Threat Model

> **Project:** Secure Digital Locker & Document Management System (DigiLocker)  
> **Course:** Secure Software Design & Development (SSDD)  
> **Tool:** Microsoft Threat Modeling Tool (TMT)  

## Summary
- **Diagrams modeled:** Level 0 - Context Diagram, Level 1 - System Decomposition
- **Threats generated:** 98 (all on Level 1 / Generic Data Flow)
- **Status:** 97 Not Started, 1 Mitigated (per CSV)
- **Priority:** 84 High, 14 Medium

## STRIDE Categories
| Category | Count |
|---|---:|
| Tampering | 28 |
| Repudiation | 14 |
| Information Disclosure | 28 |
| Elevation of Privilege | 28 |
| Spoofing | 0 |
| Denial of Service | 0 |

## What this means for D5
The D4 export is largely template-generated (generic DB/data-flow threats). During implementation we address the real threats by enforcing:
- **Spoofing/EoP:** strong auth (Argon2, MFA), server-side session checks, object-level authorization (IDOR defense)
- **Tampering:** CSRF protection, input validation, encrypted file storage, integrity checks, signed/unguessable tokens
- **Repudiation:** append-only audit log with actor/IP/timestamp and hash-chain integrity
- **Information Disclosure:** encryption at rest, least-privilege sharing, safe errors, no secret leakage
- **DoS/abuse:** upload size/type limits, login/link rate limiting, expiry/max-uses on links

> The D2 misuse cases (MC-01..MC-40) and D1 SRs are the primary implementation security checklist; D4 informs the threat model context.
