# D3 — Data Flow Diagrams (DFD)

> **Project:** Secure Digital Locker & Document Management System (DigiLocker)  
> **Course:** Secure Software Design & Development (SSDD)  
> **Team:** 62399 Abdul Rehman, 65589 Nouman Naeem, 65647 Muhammad Sagheer  
> **Instructor:** Sir Osama Raza  

## Summary
- **Notation:** Gane–Sarson style (expressed in PlantUML)
- **Levels:** Context (Level 0) → Level 1 (system decomposition) → Level 2 (per-module)
- **Security-enhanced:** trust boundaries and flows mapped to D1 SRs and D2 MCs

## DFD Elements

### External Entities (E1–E4)
| ID | Entity |
|---|---|
| E1 | End User (Document Owner / Recipient) |
| E2 | System Administrator |
| E3 | Link Visitor (unauthenticated, via secure link) |
| E4 | External Notification Channel (email/SMS gateway) |

### Processes (P1–P10)
| ID | Process | D1 Module | D2 UCs |
|---|---|---|---|
| P1 | User & Profile Management | M1 | UC-01..UC-08 |
| P2 | User Dashboard | M2 | UC-09..UC-11 |
| P3 | Digital Locker Management | M3 | UC-12..UC-16 |
| P4 | Document Management | M4 | UC-17..UC-22 |
| P5 | Sharing & Permission Management | M5 | UC-23..UC-28 |
| P6 | Temporary Access Management | M6 | UC-29..UC-34 |
| P7 | Friends & Groups Management | M7 | UC-35..UC-39 |
| P8 | Secure Link Management | M8 | UC-40..UC-44 |
| P9 | Notification & Alert Management | M9 | UC-45..UC-49 |
| P10 | Audit Logging & Access History | M10 | UC-50..UC-54 |

### Data Stores (D1–D13)
| ID | Store |
|---|---|
| D1 | Credentials |
| D2 | Sessions |
| D3 | Recovery Tokens |
| D4 | User Profiles |
| D5 | Lockers |
| D6 | Document Metadata |
| D7 | Encrypted Files |
| D8 | Sharing Permissions |
| D9 | Notifications |
| D10 | Audit Logs |
| D11 | Temporary Grants |
| D12 | Friends/Groups |
| D13 | Sharing Links |

### Trust Boundaries (TB1–TB5)
- TB1 — Untrusted External Zone (E1, E3)
- TB2 — Privileged Admin Zone (E2)
- TB3 — System Trust Boundary (P1–P10)
- TB4 — Data/Storage Trust Boundary (D1–D13)
- TB5 — External Service Boundary (E4)

## Diagrams
- **Figure 1:** Context Diagram (Level 0) — P0 + E1–E4
- **Figure 2:** Level 1 DFD — P1–P10, D1–D13, trust boundaries
- **Figures 3–12:** Level 2 DFDs for P1–P10

> Full diagrams, flow lists, data dictionary, and traceability matrix are in the original PDF.
