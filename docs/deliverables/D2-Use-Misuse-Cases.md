# D2 — Use Cases & Misuse Cases

> **Project:** Secure Digital Locker & Document Management System (DigiLocker)  
> **Course:** Secure Software Design & Development (SSDD)  
> **Team:** 62399 Abdul Rehman, 65589 Nouman Naeem, 65647 Muhammad Sagheer  
> **Instructor:** Sir Osama Raza  

## Summary

- **Use Cases:** 54 (UC-01..UC-54)
- **Misuse Cases:** 40 (MC-01..MC-40)
- **Modules:** 10 (same M1–M10 as D1)

## Actors

| Actor | Description |
|---|---|
| End User | A registered user who stores, manages, and shares documents |
| Document Owner | A user who owns a document or locker and grants/revokes access |
| Recipient | A user who receives shared documents or lockers |
| System Administrator | Manages accounts, system settings, backups, and security monitoring |
| Authentication System | Handles login, MFA, session, and password recovery |
| Notification Service | Sends alerts and reminders |
| Audit Service | Records and protects activity logs |
| Attacker | A malicious entity attempting to compromise the system |
| Unauthorized User | A user attempting to access resources without permission |

## Use Cases

| ID | Name |
|---|---|
| UC-01 | Register Account |
| UC-02 | Login |
| UC-03 | Enable Multi-Factor Authentication |
| UC-04 | Manage Profile |
| UC-05 | Change Password |
| UC-06 | Recover Password |
| UC-07 | Manage Active Sessions |
| UC-08 | Deactivate/Delete Account |
| UC-09 | View Dashboard Overview |
| UC-10 | View Recent Activity |
| UC-11 | View Unread Notifications |
| UC-12 | View Shared Items |
| UC-13 | View Expiring Access Alerts |
| UC-14 | Create Locker |
| UC-15 | Rename Locker |
| UC-16 | Delete Locker |
| UC-17 | Categorize Locker |
| UC-18 | Search/Filter Lockers |
| UC-19 | Upload Document |
| UC-20 | Preview Document |
| UC-21 | Download Document |
| UC-22 | Search/Filter Documents |
| UC-23 | Delete Document |
| UC-24 | Restore Document |
| UC-25 | Share Document |
| UC-26 | Share Locker |
| UC-27 | Assign Permissions |
| UC-28 | View Shared Items |
| UC-29 | Modify Permissions |
| UC-30 | Revoke Access |
| UC-31 | Set Expiry Date/Time |
| UC-32 | Grant One-Time Access |
| UC-33 | Revoke Before Expiry |
| UC-34 | View Expiry Status |
| UC-35 | Add Friend |
| UC-36 | Remove Friend |
| UC-37 | Create Group |
| UC-38 | Add/Remove Group Member |
| UC-39 | Rename/Delete Group |
| UC-40 | Generate Sharing Link |
| UC-41 | Password-Protect Link |
| UC-42 | Set Link Expiry |
| UC-43 | Create One-Time Link |
| UC-44 | Revoke Link |
| UC-45 | Receive Share Notification |
| UC-46 | Receive Activity Notification |
| UC-47 | Receive Expiry Reminder |
| UC-48 | Receive New Device Login Alert |
| UC-49 | Receive Security Setting Change Alert |
| UC-50 | View Login History |
| UC-51 | View Document Activity |
| UC-52 | Filter Audit Records |
| UC-53 | View Permission Changes |
| UC-54 | Monitor Security Events (Admin) |

## Misuse Cases

| ID | Name |
|---|---|
| MC-01 | Brute Force Password Attack UC-02 Login M1-SR03 (limite |
| MC-02 | Credential Stuffing UC-02 Login M1-SR02 (MFA) |
| MC-03 | Abuse Password tokens) |
| MC-04 | Session Hijacking UC-02 Login Secure session |
| MC-05 | MFA Bypass UC-03 Enable MFA M1-SR02 |
| MC-06 | Account Enumeration UC-01 Register Generic error m |
| MC-07 | Unauthorized Dashboard Access M2-SR01 (au |
| MC-08 | Notifications Notifications content) |
| MC-09 | Unauthorized Locker Modification M3-SR01 (owner |
| MC-10 | Unauthorized Locker Deletion UC-16 Delete Locker |
| MC-11 | UC-26 Share Locker |
| MC-12 | Malware Upload UC-19 Upload Document M4-SR01 (file vali |
| MC-13 | Direct File Access via URL UC-21 Download Document M4-SR02 (restricte |
| MC-14 | Data Interception (MITM) UC-19 |
| MC-15 | Document Tampering UC-20 Preview Document M4-SR04 (cryptogra |
| MC-16 | Oversized File DoS UC-19 Upload Document M4-SR01 (size vali |
| MC-17 | Unauthorized Sharing UC-25 Share Document M5-SR01 (author |
| MC-18 | Privilege Escalation M5-SR02 (least |
| MC-19 | UC-30 Revoke Access M5-SR04 (immediate revocation) |
| MC-20 | Permission Check Bypass |
| MC-21 | Access After Expiry UC-31 Set Expiry M6-SR01 (server-side |
| MC-22 | One-Time Link Reuse UC-32 Grant One-Time Access M6-SR02 (token invali |
| MC-23 | Revocation Bypass UC-33 Revoke Access M6-SR03 (immediate d |
| MC-24 | Clock Manipulation UC-34 View Expiry Status M6-NFR02 (server-sid |
| MC-25 | Unauthorized Group Data Access UC-37 Create Group M7-SR01 (au |
| MC-26 | Group Membership Privilege Abuse M7-SR02 (no |
| MC-27 | Unauthorized Group Management UC-39 Delete Group M7-SR03 (ow |
| MC-28 | Implicit Access via Group |
| MC-29 | Link Token Guessing UC-40 Generate Link M8-SR01 (cryptogr |
| MC-30 | UC-42 Set Link Expiry M8-SR02 (server-side validation) |
| MC-31 | M8-SR03 (rate limiting) |
| MC-32 | Revoked Link Access UC-44 Revoke Link M8-SR04 (immediat |
| MC-33 | UC-45 Receive Share Notification |
| MC-34 | Notification Spoofing UC-48 Receive Login Alert |
| MC-35 | Suspicious Activity Without Alert UC-49 Receive Security Alert |
| MC-36 | Cross-User Notification Access UC-45 Receive Share Notification |
| MC-37 | Audit Log Tampering UC-51 View Document Activity M10-SR |
| MC-38 | Unauthorized Log Access UC-52 Filter Audit Records M10-SR |
| MC-39 | Log Timestamp Manipulation UC-50 View Login History M10-SR |
| MC-40 | Log Integrity Compromise M10-SR |

## Module Mapping

| Module | Use Cases |
|---|---|
| M1 User & Profile | UC-01 – UC-08 |
| M2 Dashboard | UC-09 – UC-11 |
| M3 Lockers | UC-12 – UC-16 |
| M4 Documents | UC-17 – UC-22 |
| M5 Sharing | UC-23 – UC-28 |
| M6 Temporary Access | UC-29 – UC-34 |
| M7 Friends & Groups | UC-35 – UC-39 |
| M8 Secure Links | UC-40 – UC-44 |
| M9 Notifications | UC-45 – UC-49 |
| M10 Audit/History | UC-50 – UC-54 |

> For full descriptions, preconditions, flows, and misuse-case mitigations, see the original PDF.