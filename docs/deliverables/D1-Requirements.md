# D1 — Requirements (SRS)

> **Project:** Secure Digital Locker & Document Management System (DigiLocker)  
> **Course:** Secure Software Design & Development (SSDD) — Riphah International University  
> **Team:** 62399 Abdul Rehman, 65589 Nouman Naeem, 65647 Muhammad Sagheer  
> **Instructor:** Sir Osama Raza  
> **Version:** Updated D1 (Dec 25, 2026)  

## Summary

- **Modules:** 10 (M1–M10)
- **Total requirements:** 118 (51 FR + 27 NFR + 40 SR)

| Module | Name | FR | NFR | SR | Total |
|---|---|---:|---:|---:|---:|
| M1 | User and Profile Management | 5 | 2 | 5 | 12 |
| M2 | User Dashboard | 5 | 2 | 4 | 11 |
| M3 | Digital Locker Management | 5 | 3 | 4 | 12 |
| M4 | Document Management | 6 | 3 | 4 | 13 |
| M5 | Document and Locker Sharing | 5 | 3 | 3 | 11 |
| M6 | Temporary Access Management | 5 | 3 | 4 | 12 |
| M7 | Friends and Groups Management | 5 | 3 | 4 | 12 |
| M8 | Secure Sharing Links | 5 | 2 | 4 | 11 |
| M9 | Notifications and Security Alerts | 5 | 3 | 4 | 12 |
| M10 | Audit Logs and Access History | 5 | 3 | 4 | 12 |
| **Total** |  | **51** | **27** | **40** | **118** |

## Introduction

The Secure Digital Locker and Document Management System is a web-based platform designed to help users store, organize, manage and share their digital documents in a secure and controlled environment. It allows users to create digital lockers, upload files of different formats, assign sharing permissions, use temporary access links and keep track of their activities through audit logs. The system focuses on keeping personal, educational and official documents safe while making them easily accessible to authorized users. With built-in security features like encryption, access control and activity monitoring, this web-based solution aims to provide a reliable way to handle digital documents without the risks of using unprotected storage methods.

## Problem Statement

Many people still rely on local storage devices, email attachments or general cloud services to store and share their important documents. These methods often lack proper access control, secure sharing options, temporary access and a clear record of who accessed which document. Important files can be misused, shared without permission or left exposed due to weak security measures. There is also no easy way to manage different categories of documents, revoke access after sharing or track document activity. This creates a need for a dedicated, secure digital locker system that gives users full control over their documents while ensuring privacy and accountability.

## Proposed Solution

The proposed solution is to develop a secure, web-based Digital Locker and Document Management System that addresses the above issues. The system will provide user authentication, digital lockers for organization, secure file storage with encryption, controlled sharing with permission levels, temporary access links, friends and groups for easy sharing, notifications and detailed audit logs. By applying the principle of least privilege, proper validation and strong security controls, the system will ensure that only authorized users can access documents. It will also allow owners to revoke access anytime, set expiry times and monitor all activities, making document sharing safe and traceable.

## Stakeholders

- **End Users:** End users are the individuals who register on the platform to store, organize, and share their personal, educational, or official documents such as CNIC, passport, degrees, and medical reports. They are the primary beneficiaries of the system and interact with it directly on a regular basis. Their main expectations include a secure, reliable, and easy-to-use platform where they have complete control over their documents. They are also responsible for managing their own lockers, sharing permissions, and monitoring their account security.
- **Project Supervisor:** Sir Osama Raza, Faculty of Computing, Riphah International University, is the academic supervisor of this project. He provides continuous guidance throughout the project lifecycle, reviews all deliverables, and evaluates the progress of the work. His responsibilities include reviewing the project documents, providing feedback on system design, ensuring that the project meets academic and security standards, and conducting the final evaluation. His expertise and direction are essential for keeping the project aligned with its objectives and quality expectations.
- **Developers:** Nouman Naeem, Muhammad Sagheer, and Abdul Rehman are the members of the development team responsible for building the Secure Digital Locker and Document Management System. They are involved in designing the system architecture, writing the code, implementing all functional, non- functional, and security requirements, and fixing bugs throughout the development phase. They also prepare technical documentation and ensure that the final product is stable, secure, and ready for demonstration.
- **Testers:** Nouman Naeem, Muhammad Sagheer, and Abdul Rehman are also responsible for verifying that the system meets all the requirements defined in this document. They write test cases, execute functional, non-functional, and security tests, and report any bugs or vulnerabilities they find. Their role is critical because they ensure that the system works as expected, remains secure against common threats, and delivers a reliable experience to end users.
- **System Administrator:** The System Administrator is a role-based stakeholder, not a specific individual. In a real-world deployment, this role would be performed by an IT professional responsible for managing user accounts, system settings, backups, and monitoring security events. However, in this academic project, this role is fulfilled by the development team to demonstrate how system administration tasks would be handled. The responsibilities include maintaining system health, reviewing audit logs, handling incidents, and ensuring smooth operation of the platform.

---

## Modules & Requirements

### M1 — User and Profile Management

This module covers user registration, login, profile management, password handling and account recovery.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M1-FR01 | The system shall allow new users to register by providing their name, email and password. |
| M1-FR02 | The system shall allow registered users to log in using their email and password. |
| M1-FR03 | The system shall allow users to view and update their profile information. |
| M1-FR04 | The system shall allow authenticated users to change their password after verifying their current one. |
| M1-FR05 | The system shall provide a secure password recovery option for users who forget their password. |

#### Non-Functional Requirements (NFR) — 2

| ID | Requirement |
|---|---|
| M1-NFR01 | The system shall provide a user-friendly registration form with clear field labels, simple instructions, and meaningful error messages |
| M1-NFR02 | Login requests shall be processed within 3 seconds under normal conditions. |

#### Security Requirements (SR) — 5

| ID | Requirement |
|---|---|
| M1-SR01 | Passwords shall be stored using a strong password hashing algorithm. |
| M1-SR02 | Multi-Factor Authentication (MFA) shall be provided as an additional security measure. |
| M1-SR03 | The system shall limit login attempts to a maximum of three consecutive failed attempts |
| M1-SR04 | Password recovery tokens shall be single-use, time-limited and tied to identity verification. |
| M1-SR05 | Deactivated accounts shall be blocked from login and account deletion shall follow defined data retention policies. |

### M2 — User Dashboard

The dashboard gives users a quick overview of their lockers, documents, recent activity, notifications and security status.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M2-FR01 | recent activities. The dashboard shall show recent activities like uploads, downloads and sharing |
| M2-FR02 | changes. |
| M2-FR03 | The dashboard shall display unread notifications. The dashboard shall show documents shared by the user and documents shared |
| M2-FR04 | with the user separately. |
| M2-FR05 | The dashboard shall highlight shared items and links that are about to expire. |

#### Non-Functional Requirements (NFR) — 2

| ID | Requirement |
|---|---|
| M2-NFR01 | browsers. |
| M2-NFR02 | The system shall load and display dashboard data within 3 seconds under normal operating conditions. |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M2-SR01 | Only authenticated users shall see their own dashboard data. |
| M2-SR02 | Notifications shall not reveal full document contents or sensitive personal details. |
| M2-SR03 | Security alerts for important account events shall be shown on the dashboard. Activity records shown on the dashboard shall come from protected audit |
| M2-SR04 | records. |

### M3 — Digital Locker Management

This module allows users to create and manage digital lockers to organize their documents.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M3-FR01 | Users shall be able to create multiple lockers with a name and optional description. |
| M3-FR02 | Locker owners shall be able to rename their lockers. |
| M3-FR03 | Locker owners shall be able to delete lockers with proper confirmation. |
| M3-FR04 | Users shall be able to categorize lockers as Personal, Education, Work or |
| M3-FR05 | Family. Users shall be able to search lockers by name and filter by category. |

#### Non-Functional Requirements (NFR) — 3

| ID | Requirement |
|---|---|
| M3-NFR01 | Locker operations shall be simple and easy to perform such as creating, viewing, updating, and deleting lockers. |
| M3-NFR02 | The system shall show clear success or error messages for locker operations. |
| M3-NFR03 | The locker structure shall support multiple lockers without affecting performance. |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M3-SR01 | Only the locker owner or authorized users shall be allowed to modify or delete a locker. |
| M3-SR02 | Locker access requests shall be authorized before granting access. Deleted lockers and their contents shall follow a defined recovery window where |
| M3-SR03 | applicable. |
| M3-SR04 | Locker sharing shall enforce only the permissions explicitly granted by the owner. |

### M4 — Document Management

This module handles uploading, viewing, downloading, searching, filtering, deleting, restoring and maintaining document integrity.

#### Functional Requirements (FR) — 6

| ID | Requirement |
|---|---|
| M4-FR01 | lockers. |
| M4-FR02 | Users with permission shall be able to preview supported document formats. |
| M4-FR03 | Users with download permission shall be able to download documents. |
| M4-FR04 | Users shall be able to search documents by file name and metadata. |
| M4-FR05 | Users shall be able to filter documents by file type, upload date and locker category. |
| M4-FR06 | Users shall be able to delete and restore documents within the allowed recovery time. |

#### Non-Functional Requirements (NFR) — 3

| ID | Requirement |
|---|---|
| M4-NFR01 | Upload progress shall be shown with clear success or failure messages. |
| M4-NFR02 | The system shall clearly state supported file types and maximum file size limits. |
| M4-NFR03 | Document storage shall be reliable with appropriate backup measures. |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M4-SR01 | The system shall validate uploaded files by checking their file type, size, and content before accepting and storing them. |
| M4-SR02 | Documents shall be stored securely with restricted direct access to file locations. Documents shall be encrypted at rest and transmitted over secure channels |
| M4-SR03 | Cryptographic hashes shall be used to detect unauthorized changes to stored |
| M4-SR04 | (HTTPS/TLS). documents. |

### M5 — Document and Locker Sharing

This module allows sharing of documents and lockers with specific users while assigning appropriate permissions.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M5-FR01 | Document owners shall be able to share documents with selected registered users. Locker owners shall be able to share entire lockers with selected registered |
| M5-FR02 | users. |
| M5-FR03 | Owners shall be able to assign permissions such as view, download, edit or re- share. |
| M5-FR04 | Users shall be able to view documents and lockers shared with them. |
| M5-FR05 | Owners shall be able to modify permissions and revoke access to shared items. |

#### Non-Functional Requirements (NFR) — 3

| ID | Requirement |
|---|---|
| M5-NFR01 | The sharing process shall clearly show the selected item, recipient and assigned permissions. |
| M5-NFR02 | Permission labels shall be clear and easy to understand. |
| M5-NFR03 | Permission changes shall be applied correctly and reflected immediately. |

#### Security Requirements (SR) — 3

| ID | Requirement |
|---|---|
| M5-SR01 | Only authorized users shall be able to share documents or lockers. |
| M5-SR02 | The principle of least privilege shall be followed when granting permissions. |
| M5-SR04 | Access shall be revoked immediately after permission removal. |

### M6 — Temporary Access Management

This module manages access granted for a limited time or for a restricted number of uses.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M6-FR01 | Owners shall be able to set an expiry date and time for shared access. |
| M6-FR02 | Owners shall be able to choose an appropriate access duration. |
| M6-FR03 | Owners shall be able to grant one-time access where needed. |
| M6-FR04 | Owners shall be able to revoke temporary access before expiry. |
| M6-FR05 | Owners shall be able to view expiry status of temporary access. |

#### Non-Functional Requirements (NFR) — 3

| ID | Requirement |
|---|---|
| M6-NFR01 | Temporary access shall expire automatically at the set time. |
| M6-NFR02 | Expiry calculations shall be based on server-side time. |
| M6-NFR03 | Clear messages shall be shown when access expires or is revoked. |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M6-SR01 | Server-side checks shall validate expiry for all protected requests. |
| M6-SR02 | One-time access tokens shall be invalidated after successful use. |
| M6-SR03 | Revoked access shall be denied immediately. |
| M6-SR04 | Events related to temporary access shall be logged for audit purposes. |

### M7 — Friends and Groups Management

This module helps users manage connections and groups to make sharing easier.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M7-FR01 | Users shall be able to add registered users to their friends list. |
| M7-FR02 | Users shall be able to remove users from their friends list. |
| M7-FR03 | Users shall be able to create groups with a name and description. |
| M7-FR04 | Group owners/managers shall be able to add or remove group members. |
| M7-FR05 | Group owners shall be able to rename or delete groups after confirmation. |

#### Non-Functional Requirements (NFR) — 3

| ID | Requirement |
|---|---|
| M7-NFR01 | Group management shall be simple and user-friendly. |
| M7-NFR02 | Group members and details shall be displayed clearly. |
| M7-NFR03 | Membership changes shall be applied correctly and reliably. |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M7-SR01 | Group details shall only be accessible to authorized members. |
| M7-SR02 | Joining a group shall not automatically grant access to documents or lockers. |
| M7-SR03 | Only group owners/managers shall perform restricted group management actions. |
| M7-SR04 | Document access for group members shall be checked independently based on assigned permissions. |

### M8 — Secure Sharing Links

This module allows generating protected links for sharing documents securely.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M8-FR01 | Authorized users shall be able to generate sharing links for selected documents. |
| M8-FR02 | Owners shall be able to password-protect sharing links. |
| M8-FR03 | Owners shall be able to set expiry for sharing links. |
| M8-FR04 | Owners shall be able to create one-time sharing links. |
| M8-FR05 | Owners shall be able to revoke sharing links at any time. |

#### Non-Functional Requirements (NFR) — 2

| ID | Requirement |
|---|---|
| M8-NFR01 | Link creation shall be simple with clear options. |
| M8-NFR02 | The system shall show link status (active, expired, used, or revoked). |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M8-SR01 | The system shall generate unique and unpredictable sharing link tokens using a cryptographically secure random number generator. |
| M8-SR02 | All link validations shall be done on the server. |
| M8-SR03 | Password-protected links shall be secured with proper verification and rate limiting. |
| M8-SR04 | The system shall immediately deny access to revoked sharing links. |

### M9 — Notifications and Security Alerts

This module notifies users about sharing activities, account changes, expiring access and suspicious events.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M9-FR01 | Users shall be notified when documents or lockers are shared with them. |
| M9-FR02 | The system shall notify document owners of relevant document activities, such as viewing, downloading, and sharing, where applicable. |
| M9-FR03 | Users shall receive reminders before temporary access expires. |
| M9-FR04 | Users shall be alerted about logins from new or unrecognized devices. |
| M9-FR05 | Users shall be alerted when critical security settings are changed. |

#### Non-Functional Requirements (NFR) — 3

| ID | Requirement |
|---|---|
| M9-NFR01 | The system shall deliver notifications within 5 seconds of the triggering event under normal operating conditions. |
| M9-NFR02 | Notification messages shall be clear and easy to understand. |
| M9-NFR03 | The system shall allow users to customize their non-essential notification preferences. |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M9-SR01 | Notifications shall not expose sensitive document content or personal details. |
| M9-SR02 | Security notifications shall be sent to verified contact channels. |
| M9-SR03 | The system shall monitor user activities, detect suspicious behavior, and generate timely security alerts to notify relevant users or administrators. |
| M9-SR04 | Users shall only access their own notifications. |

### M10 — Audit Logs and Access History

This module records important system activities to support security review and accountability.

#### Functional Requirements (FR) — 5

| ID | Requirement |
|---|---|
| M10-FR01 | The system shall log successful and failed login attempts with timestamps. |
| M10-FR02 | The system shall log key document activities including uploads, downloads, deletions and sharing changes. |
| M10-FR03 | Users shall be able to view access history for resources they are authorized to review. Authorized users shall be able to filter audit records by date, event type or |
| M10-FR04 | relevant document. |
| M10-FR05 | The system shall securely log all permission grants, modifications, and revocations, including the responsible user and timestamp. |

#### Non-Functional Requirements (NFR) — 3

| ID | Requirement |
|---|---|
| M10-NFR01 | Audit logs shall have clear descriptions, consistent timestamps and defined categories. |
| M10-NFR02 | Audit logs shall be retained as per defined retention policy and applicable regulations. |
| M10-NFR03 | The system shall retrieve and filter audit logs efficiently, providing search results within 3 seconds under normal operating conditions. |

#### Security Requirements (SR) — 4

| ID | Requirement |
|---|---|
| M10-SR01 | Audit logs shall be protected against unauthorized modification or deletion. |
| M10-SR02 | Access to audit logs shall be restricted based on user roles. |
| M10-SR03 | All logged events shall include accurate timestamps and relevant details. Cryptographic hashes or integrity checks shall be used to help maintain log |
| M10-SR04 | Cryptographic hashes or integrity checks shall be used to help maintain log integrity. |

## Conclusion

The requirements identified for the Secure Digital Locker and Document Management System cover its core functionality, usability, performance and security aspects. Each module has been analyzed to ensure that functional requirements are clear, non-functional requirements are measurable, and security requirements are explicitly defined. This structured documentation establishes a strong foundation for secure system design and implementation in subsequent project phases.
