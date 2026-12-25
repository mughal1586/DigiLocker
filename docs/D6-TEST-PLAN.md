# D6 Test Plan — Secure Digital Locker (DigiLocker)

This plan supports D6 (Testing) and maps manual test cases to D1 requirements, D2 use cases/misuse cases, and the automated pytest suite.

## 1. Test environment

- App: local Django development server (`python manage.py runserver`) at `http://127.0.0.1:8000`.
- Automated: `.venv/bin/pytest -q` (99 tests) and `python manage.py check`.
- Accounts: two verified local accounts (Owner, Recipient) and one unverified account, created per test run. Demo accounts live only in local `db.sqlite3`, which is gitignored; never commit credentials, `.env`, `db.sqlite3`, or `media/`.
- Browsers: one normal window (Owner/Recipient) and one incognito/private window (public visitor).
- Email: console backend in development; verification/reset links are read from the terminal output.
- Test files (small sample): `.pdf` (starts with `%PDF-`), `.png` (PNG signature), `.jpg`, `.txt` (UTF-8), `.docx` (ZIP signature); invalid files: renamed PDF, binary `.txt`, oversize file, disallowed `.exe`.

## 2. Automated test summary

| Area | Test files | Focus |
|---|---|---|
| M1 Accounts | `tests/test_accounts/test_auth.py`, `test_email_verification.py`, `test_mfa.py`, `test_profile_password.py`, `test_hardening.py` | registration, verification, resend throttling, login by email/username, lockout, MFA encryption and code throttling, profile/theme preference, password change/reset, sessions, deactivation/deletion |
| M2 Dashboard | `tests/test_dashboard/test_dashboard.py` | owner-scoped counts, shared lists, alerts, expiring items, login requirement |
| M3 Lockers | `tests/test_lockers/test_lockers.py` | CRUD, owner scoping, categories, search/filter, soft-delete/restore window |
| M4 Documents | `tests/test_documents/test_documents.py` | encryption + fail-closed upload, download authz, upload validation, preview/integrity, filters, trash/restore, trashed locker blocking |
| M5 Sharing | `tests/test_sharing/test_sharing.py`, `test_permissions.py` | permissions, update/revoke, re-share chain, shared locker, temp grant consumption |
| M6 Temporary access | `tests/test_temporary_access/test_temporary_access.py` | durations, expiry, revocation, one-time use, validation |
| M7 Contacts/Groups | `tests/test_contacts/test_contacts.py` | friends, group roles, member-only visibility, owner-only actions, no implicit doc access |
| M8 Secure links | `tests/test_links/test_links.py` | token entropy, max uses, expiry/revocation, password gate, rate limiting, tamper detection |
| M9 Notifications | `tests/test_notifications/test_notifications.py` | immediate notifications, preferences, new device/login alerts, suspicious activity, isolation, safe links |
| M10 Audit | `tests/test_audit/test_audit.py`, `test_audit_visibility.py` | login events, scoped visibility, filters, hash chain, tamper detection |
| Smoke | `tests/test_smoke.py` | custom user model, root redirect |

## 3. Functional manual test cases (D2 use cases)

| UC | Use case | Steps / verification | Expected | Automated coverage |
|---|---|---|---|---|
| UC-01 | Register Account | Submit registration with first name, email, username, password; try duplicate email; try missing first name | Account created unverified; confirmation page; no auto-login; validation errors shown | `test_auth.py::test_register_creates_unverified_user_and_sends_email`, `test_hardening.py::test_registration_stores_name_fields` |
| UC-02 | Login | Login with email and with username; try wrong password; try unverified account | Success -> dashboard; unverified blocked with message; generic error for wrong credentials | `test_auth.py`, `test_hardening.py::test_login_accepts_email_address`, `test_hardening.py::test_lockout_after_three_failures_blocks_even_correct_password` |
| UC-03 | Enable MFA | Profile -> Enable MFA -> scan QR -> submit TOTP code; logout and login again; enter 5 wrong codes; try disabling with a wrong password then the current password | MFA enabled; stored secret encrypted (`enc:`); login asks for code; wrong code rejected; repeated wrong codes trigger a temporary throttle; disabling MFA requires the current password | `test_mfa.py::test_mfa_setup_enables_mfa`, `test_login_with_mfa_requires_code`, `test_mfa_verify_completes_login`, `test_mfa_verify_throttles_repeated_invalid_codes`, `test_mfa_disable_requires_current_password` |
| UC-04 | Manage Profile | Update name, phone, theme; change email with a second browser signed in | Fields saved; theme persists for the user; email change requires re-verification, signs user out, and revokes other sessions | `test_profile_password.py::test_profile_update`, `test_theme_preference_endpoint_persists_toggle`, `test_hardening.py::test_email_change_requires_reverification_before_login`, `test_email_change_revokes_all_existing_sessions` |
| UC-05 | Change Password | Profile -> Change password with correct old password; try wrong old password | Password changed, security alert created, old password rejected | `test_profile_password.py::test_password_change`, `test_notifications.py::test_password_change_and_mfa_disable_are_security_alerts` |
| UC-06 | Recover Password | Forgot password -> submit email -> open reset link -> set new password; reuse old link | Password reset works; token single-use/expiring | `test_profile_password.py::test_password_reset_sends_email` + manual token reuse check |
| UC-07 | Manage Active Sessions | Sign in from two browsers; profile lists sessions; revoke other session; revoke current session | Other session immediately redirected to login; current session remains until revoked | `test_hardening.py::test_profile_session_listing_and_revoking_other_sessions` |
| UC-08 | Deactivate/Delete Account | Submit wrong password then correct password on deactivate; repeat for delete with `DELETE` confirmation | Deactivated/deleted accounts cannot sign in; deletion removes files/content, anonymizes profile, keeps audit | `test_hardening.py::test_deactivation_requires_password_and_blocks_login`, `test_account_deletion_purges_files_and_anonymizes_but_keeps_audit` |
| UC-09 | View Dashboard Overview | Open `/dashboard/` | Owner-scoped locker/document/share counts and sections load | `test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists` |
| UC-10 | View Recent Activity | Upload/share/download, then return to dashboard | Recent activity from `AuditEvent` visible only for authorized resources | `test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists` |
| UC-11 | View Unread Notifications | Trigger a share and security action; view dashboard and sidebar badge | Unread count/list updates; only own notifications shown | `test_dashboard.py`, `test_notifications.py::test_notification_isolation_and_mark_read` |
| UC-12 | View Shared Items | Recipient opens Sharing page after document/locker share and temp grant | Shared-by-me and shared-with-me lists show correct items, permissions, status, expiry | `test_sharing.py`, `test_permissions.py::test_shared_locker_view_download_and_edit_permissions` |
| UC-13 | View Expiring Access Alerts | Create share/temp grant/link expiring soon; open dashboard as owner/recipient | Expiring-soon section lists items sorted by expiry | `test_dashboard.py::test_dashboard_highlights_expiring_shares_temp_access_and_links` |
| UC-14 | Create Locker | Create locker with description and category | Locker appears in list; invalid/duplicate name shows error; audit event logged | `test_lockers.py::test_create_locker`, `test_locker_category_search_and_filter` |
| UC-15 | Rename Locker | Edit own locker; try editing another user's locker | Owner update succeeds; non-owner gets 404 | `test_lockers.py::test_user_cannot_edit_other_users_locker` |
| UC-16 | Delete Locker | Delete own locker -> confirm; inspect Trash; restore | Soft-deleted, hidden from list, restorable within 30 days; blocked after window | `test_lockers.py::test_locker_soft_delete_and_restore_window` |
| UC-17 | Categorize Locker | Create/edit lockers across Personal/Education/Work/Family | Category saved, displayed and filterable | `test_lockers.py::test_locker_category_search_and_filter` |
| UC-18 | Search/Filter Lockers | Search by partial name; filter by category; clear filters | Matching lockers only; empty state when no match; invalid category ignored safely | `test_lockers.py::test_locker_category_search_and_filter` |
| UC-19 | Upload Document | Upload valid txt/pdf/png/jpg/docx; test fake extension, binary txt, oversize, disallowed extension | Valid upload encrypted at rest and listed; invalid upload rejected with message and no record | `test_documents.py::test_upload_encrypts_file_and_download_decrypts`, `test_upload_rejects_content_not_matching_extension` |
| UC-20 | Preview Document | Open document detail -> Preview; open preview endpoint as owner, permitted share, and unauthorized user; tamper file | Supported types render inline with `nosniff`; disallowed preview redirects; unauthorized 404/403; tampering detected | `test_documents.py::test_preview_and_integrity_check`, `test_permissions.py::test_download_permission_allows_preview_view_and_edit` |
| UC-21 | Download Document | Download own doc; recipient with/without download permission; tampered file | Authorized returns decrypted bytes with attachment header; denied otherwise; tampering redirects with integrity error/audit | `test_documents.py::test_upload_encrypts_file_and_download_decrypts`, `test_user_cannot_download_other_users_document`, `test_preview_and_integrity_check` |
| UC-22 | Search/Filter Documents | Filter by name, type, locker category, upload date range | Matching documents only; empty state; malformed dates ignored | `test_documents.py::test_document_search_filters_and_soft_delete_restore` |
| UC-23 | Delete Document | Delete own doc with confirmation; delete as non-owner | Soft-deleted, hidden from list; non-owner receives 404 | `test_documents.py::test_document_search_filters_and_soft_delete_restore` |
| UC-24 | Restore Document | Restore from Document Trash; attempt after recovery window | Restored within window; 404 after expiry | `test_documents.py::test_document_search_filters_and_soft_delete_restore` |
| UC-25 | Share Document | Share document with verified recipient; try self/unverified/owner/duplicate | Share created, recipient notified; invalid targets rejected | `test_sharing.py::test_create_share_and_recipient_can_download`, `test_unverified_recipient_rejected` |
| UC-26 | Share Locker | Share whole locker with recipient; recipient opens shared locker page; outsider tries | Recipient sees documents under granted permission; outsider 404 | `test_permissions.py::test_shared_locker_view_download_and_edit_permissions` |
| UC-27 | Assign Permissions | Create shares with view, download, edit and re-share permissions | Each level enforces correct access; labels clear on form/list | `test_sharing.py::test_view_only_cannot_download`, `test_permissions.py::test_download_permission_allows_preview_view_and_edit`, `test_reshare_permission_and_revocation_chain` |
| UC-28 | View Shared Items | Recipient opens shared document, shared locker, temp grant | Access checks run per request; denied if revoked/expired/used | `test_sharing.py`, `test_permissions.py`, `test_temporary_access.py` |
| UC-29 | Modify Permissions | Owner updates permission on share; recipient refreshes; outsider tries update; invalid value | Immediate effect; outsider 404; invalid value rejected; audit logged | `test_permissions.py::test_owner_can_update_permission_and_immediate_effect` |
| UC-30 | Revoke Access | Owner revokes share/re-share; recipient retries immediately; stranger attempts revoke | Access denied immediately; re-share chain access also depends on source grant | `test_sharing.py::test_revoke_immediately_blocks_access`, `test_permissions.py::test_reshare_permission_and_revocation_chain` |
| UC-31 | Set Expiry Date/Time | Create share with expiry, temp grant with 1h/24h/7d/custom; past expiry rejected | Expires server-side automatically; past custom expiry rejected | `test_temporary_access.py::test_grant_duration_and_recipient_download`, `test_create_validation_unverified_self_and_past` |
| UC-32 | Grant One-Time Access | Create one-time temp grant; recipient accesses once; retry | First successful use consumes grant; retry returns 403 with clear message | `test_temporary_access.py::test_one_time_grant_invalidated_after_use`, `test_permissions.py::test_temp_view_one_time_consumed_on_preview_not_detail` |
| UC-33 | Revoke Before Expiry | Owner revokes active temp grant; recipient retries | Immediate denial with clear message; audit event | `test_temporary_access.py::test_revoked_grant_denied_immediately` |
| UC-34 | View Expiry Status | Owner/recipient view temp access index and shared page | Status labels Active/Used/Expired/Revoked and expiry timestamps shown | `test_temporary_access.py::test_grant_duration_and_recipient_download`, `test_expired_grant_denied_with_clear_message` |
| UC-35 | Add Friend | Add verified user by email; try self/unverified/unknown/duplicate | Friend added; invalid requests rejected with errors | `test_contacts.py::test_friend_add_and_remove`, `test_friend_validation_rejects_self_unverified_unknown_duplicate` |
| UC-36 | Remove Friend | Remove friend from list | Entry removed; other side unaffected as directional | `test_contacts.py::test_friend_add_and_remove` |
| UC-37 | Create Group | Create group with name/description; duplicate name | Group created with owner membership; duplicate rejected | `test_contacts.py::test_create_group_owner_membership_and_duplicate_name` |
| UC-38 | Add/Remove Group Member | Owner/manager adds member; manager tries removing manager/owner; owner promotes/demotes | Allowed actions succeed; unauthorized/role violations 404/403; membership never grants doc access | `test_contacts.py::test_member_management_permissions`, `test_only_owner_promotes_and_demotes`, `test_group_membership_does_not_grant_document_access` |
| UC-39 | Rename/Delete Group | Owner renames/deletes after confirmation; manager/member/stranger tries | Owner-only succeeds; others denied | `test_contacts.py::test_only_owner_renames_and_deletes_group` |
| UC-40 | Generate Sharing Link | Create link for own document with expiry/max uses; try other user's document | Link created with high-entropy token; cross-owner creation 404 | `test_links.py::test_create_and_use_secure_link`, `test_cannot_create_link_for_others_document` |
| UC-41 | Password-Protect Link | Create password link; visit without/with wrong/with correct password | Password gate shown; wrong rejected; correct grants session access; throttled after 5 failures | `test_links.py::test_password_protected_link`, `test_password_link_rate_limited_after_failed_attempts` |
| UC-42 | Set Link Expiry | Create expired link (past rejected); simulate expiry then visit | Past expiry rejected at creation; expired link returns denied 404 | `test_links.py::test_revoked_and_expired_links_denied` |
| UC-43 | Create One-Time Link | Create link with max uses 1; download once; retry | First download works; second denied | `test_links.py::test_link_max_uses_enforced` |
| UC-44 | Revoke Link | Owner revokes; visitor retries; stranger tries revoke | Immediate denial; stranger 404 | `test_links.py::test_revoked_and_expired_links_denied`, `test_stranger_cannot_manage_link` |
| UC-45 | Receive Share Notification | Share document/locker with recipient; check dashboard/sidebar/notifications | In-app notification appears immediately; only recipient sees it | `test_notifications.py::test_share_creates_immediate_recipient_notification`, `test_notification_isolation_and_mark_read` |
| UC-46 | Receive Activity Notification | Recipient views/downloads owner's document; owner downloads own | Owner notified for non-owner view/download only; message has no sensitive content | `test_notifications.py::test_download_notifies_owner_but_not_for_own_download` |
| UC-47 | Receive Expiry Reminder | Temp grant expiring within 24h; visit notifications/dashboard | Reminder created once; link to notifications; idempotent | `test_notifications.py::test_temporary_access_notifications_and_expiry_reminder` |
| UC-48 | Receive New Device Login Alert | Login from new user-agent/language digest; login again from same digest | Alert on first new device; no duplicate for known device; email sent to verified address | `test_notifications.py::test_new_device_login_alert_and_email` |
| UC-49 | Receive Security Setting Change Alert | Change password, reset password, enable/disable MFA, change email | Security notification + email; appears on dashboard alerts | `test_notifications.py::test_password_change_and_mfa_disable_are_security_alerts`, `test_accounts/test_hardening.py::test_email_change_requires_reverification_before_login` |
| UC-50 | View Login History | Login success/failure; view audit page | Login events with timestamps; only own actions unless staff | `test_audit.py::test_login_creates_audit_event`, `test_audit_visibility.py::test_audit_visibility_owner_and_staff` |
| UC-51 | View Document Activity | Upload/download/view/share/delete doc; view audit as owner/stranger/staff | Owner sees activity on own resources; stranger none; staff all | `test_audit_visibility.py::test_audit_visibility_owner_and_staff` |
| UC-52 | Filter Audit Records | Filter by action, target type, date range, resource ID | Matching rows only; malformed dates ignored | `test_audit_visibility.py::test_audit_filters` |
| UC-53 | View Permission Changes | Modify/revoke share/temp/link; view audit with target filter | Permission grant/modify/revoke events include actor and target in chain | `test_permissions.py::test_owner_can_update_permission_and_immediate_effect`, `test_audit_visibility.py::test_audit_chained_events_have_links` |
| UC-54 | Monitor Security Events (Admin) | Regular user tries `?verify=1`; staff opens audit; verify chain; tamper event in shell then verify | Regular user gets no global verification; staff sees all events; verification reports intact then fails at tampered event | `test_audit_visibility.py::test_audit_visibility_owner_and_staff`, `test_audit_hash_chain_detects_tampering` |

## 4. Security / misuse-case verification matrix

| MC | Threat (D2) | Mitigation verified | Automated test / manual check |
|---|---|---|---|
| MC-01 | Brute-force password attack | 3-failure lockout persisted in `LoginThrottle`, 15-minute window; failures audited | `test_hardening.py::test_lockout_after_three_failures_blocks_even_correct_password`; manual: 3 wrong passwords then correct is refused |
| MC-02 | Credential stuffing | MFA challenge after valid password; failed-code throttling; rate-limit alerts | `test_mfa.py::test_login_with_mfa_requires_code`, `test_mfa_verify_throttles_repeated_invalid_codes`, `test_notifications.py::test_repeated_failed_logins_trigger_suspicious_alert_and_admin` |
| MC-03 | Password reset token abuse | Django token bound to user/password/timestamp; single-use; 30-minute timeout | Manual: reset link reused after password change is rejected |
| MC-04 | Session hijacking | HttpOnly/secure cookies (non-debug), session revocation, session rotation on login | `test_hardening.py::test_profile_session_listing_and_revoking_other_sessions`; inspect cookie flags |
| MC-05 | MFA bypass | Login only completes after TOTP verify; pending user id alone cannot authenticate; 5 invalid codes per 15 minutes trigger a temporary throttle; inactive/unverified pending users are rejected | `test_mfa.py::test_login_with_mfa_requires_code`, `test_mfa_verify_completes_login`, `test_mfa_verify_throttles_repeated_invalid_codes` |
| MC-06 | Account enumeration | Registration duplicate email error is expected but login/reset use generic responses; verification resend generic | Manual: unknown vs known reset/resend response identical |
| MC-07 | Unauthorized dashboard access | `@login_required` + owner-scoped querysets | `test_dashboard.py::test_dashboard_requires_login`, `test_dashboard_shows_real_scoped_counts_and_shared_lists` |
| MC-08 | Sensitive data in notifications | Generic message text; no document contents | `test_notifications.py::test_download_notifies_owner_but_not_for_own_download` |
| MC-09 | Unauthorized locker modification | Owner-scoped edits; shared edit requires edit permission | `test_lockers.py::test_user_cannot_edit_other_users_locker`, `test_permissions.py::test_shared_locker_view_download_and_edit_permissions` |
| MC-10 | Unauthorized locker deletion | Delete/restore owner-scoped; confirmation page | `test_lockers.py::test_locker_soft_delete_and_restore_window` |
| MC-11 | Unauthorized locker sharing | Share form restricts target to owned or re-shareable lockers | `test_sharing.py::test_stranger_cannot_share_or_revoke`, `test_permissions.py::test_reshare_permission_and_revocation_chain` |
| MC-12 | Malware upload | Extension/MIME allowlist + magic-byte/content checks | `test_documents.py::test_upload_rejects_content_not_matching_extension` |
| MC-13 | Direct file access via URL | No public media route; downloads/previews require authorization | `test_documents.py::test_user_cannot_download_other_users_document`; manual: direct `/media/...` request fails/denied |
| MC-14 | Data interception (MITM) | HTTPS/secure cookie/CSRF settings for non-debug deployment (`DJANGO_DEBUG=False` + `DJANGO_SECURE_SSL_REDIRECT`/`DJANGO_SECURE_HSTS_*` env values, secure cookies); no plaintext secrets in URLs | Manual deployment check: `DJANGO_DEBUG=False DJANGO_SECURE_SSL_REDIRECT=True DJANGO_SECURE_HSTS_SECONDS=31536000 DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=True DJANGO_SECURE_HSTS_PRELOAD=True python manage.py check --deploy` (expects 0 issues) |
| MC-15 | Document tampering | SHA-256 verified after decrypt; mismatch blocks response and audit | `test_documents.py::test_preview_and_integrity_check`, `test_links.py::test_link_download_detects_tampered_stored_document` |
| MC-16 | Oversized file DoS | `MAX_UPLOAD_SIZE_MB` rejection and file input help | `test_documents.py::test_upload_rejects_content_not_matching_extension` + manual oversize upload |
| MC-17 | Unauthorized sharing | Share form validates ownership/reshare permission; recipient must be verified | `test_sharing.py::test_unverified_recipient_rejected`, `test_permissions.py::test_reshare_permission_and_revocation_chain` |
| MC-18 | Privilege escalation | Permission ranking; re-share cannot grant re-share; grantor's own permission caps re-share | `test_permissions.py::test_reshare_permission_and_revocation_chain` |
| MC-19 | Revocation bypass | `revoked_at` checked on every access; re-share chain checks source grant | `test_sharing.py::test_revoke_immediately_blocks_access`, `test_permissions.py::test_reshare_permission_and_revocation_chain` |
| MC-20 | Permission check bypass | Central `effective_*` helpers called in every viewed/downloaded view | `test_sharing.py::test_view_only_cannot_download`, `test_permissions.py::test_download_permission_allows_preview_view_and_edit` |
| MC-21 | Access after expiry | Server-side expiry filter on shares/temp/link | `test_temporary_access.py::test_expired_grant_denied_with_clear_message`, `test_links.py::test_revoked_and_expired_links_denied` |
| MC-22 | One-time link/grant reuse | Atomic use increment; `used_at__isnull` conditional update | `test_links.py::test_link_max_uses_enforced`, `test_temporary_access.py::test_one_time_grant_invalidated_after_use` |
| MC-23 | Revocation bypass (temp) | `revoked_at` set; immediate denial with 403 page | `test_temporary_access.py::test_revoked_grant_denied_immediately` |
| MC-24 | Clock manipulation | All expiry checks use server `timezone.now()`; no client timestamps trusted | `test_temporary_access.py::test_expired_grant_denied_with_clear_message` + design review |
| MC-25 | Unauthorized group data access | Group list/detail only for members; non-member 404 | `test_contacts.py::test_group_visibility_only_for_members` |
| MC-26 | Group membership privilege abuse | Roles enforced on add/remove/promote/demote/rename/delete | `test_contacts.py::test_member_management_permissions`, `test_only_owner_promotes_and_demotes` |
| MC-27 | Unauthorized group management | Owner-only rename/delete/promote/demote; managers scoped | `test_contacts.py::test_only_owner_renames_and_deletes_group` |
| MC-28 | Implicit access via group | Groups have no relation to documents/shares; explicit grants only | `test_contacts.py::test_group_membership_does_not_grant_document_access` |
| MC-29 | Link token guessing | `secrets.token_urlsafe(32)` unique indexed token | `test_links.py::test_create_and_use_secure_link` |
| MC-30 | Link expiry bypass | Server-side `is_active` + target available check per request | `test_links.py::test_revoked_and_expired_links_denied` |
| MC-31 | Link password brute force | 5 failed attempts per token+IP / 15 minutes via cache, 429, audit event | `test_links.py::test_password_link_rate_limited_after_failed_attempts` |
| MC-32 | Revoked link access | `revoked_at` checked on view and download | `test_links.py::test_revoked_and_expired_links_denied` |
| MC-33 | Notification spoofing / malicious links | Notification links only allow internal paths; external URLs not redirected | `test_notifications.py::test_external_notification_link_not_redirected` |
| MC-34 | New-device alert spoofing | Device digest derived server-side from request headers; alerts only for authenticated accounts | `test_notifications.py::test_new_device_login_alert_and_email` |
| MC-35 | Suspicious activity without alert | Threshold 5 failures / 15 min creates user + staff security alerts with cache dedupe | `test_notifications.py::test_repeated_failed_logins_trigger_suspicious_alert_and_admin` |
| MC-36 | Cross-user notification access | All notification views filter by `user=request.user`; mark-read scoped | `test_notifications.py::test_notification_isolation_and_mark_read` |
| MC-37 | Audit log tampering | Hash chain with `prev_hash`/`entry_hash`; verify page exposes mismatch | `test_audit_visibility.py::test_audit_hash_chain_detects_tampering` |
| MC-38 | Unauthorized log access | Regular users see own/owned-resource events; staff see all; login required; global chain verification is staff-only | `test_audit_visibility.py::test_audit_visibility_owner_and_staff`, `test_audit_hash_chain_detects_tampering` |
| MC-39 | Log timestamp manipulation | Server-generated timestamps; hash covers timestamp/action/actor/target/metadata/IP/user-agent; forwarded IP headers ignored unless `TRUST_X_FORWARDED_FOR=True` | `test_audit_visibility.py::test_audit_chained_events_have_links`, `test_audit_hash_chain_detects_tampering`, `test_audit_hash_detects_ip_and_user_agent_tampering`, `test_audit_client_ip_ignores_forwarded_header_unless_trusted` |
| MC-40 | Log integrity compromise | Chain verification recomputes every event; tamper to action, IP, or user agent detected at first bad event | `test_audit_visibility.py::test_audit_hash_chain_detects_tampering`, `test_audit_hash_detects_ip_and_user_agent_tampering` |

## 5. Non-functional checks

| Check | How to verify | Target / result |
|---|---|---|
| Login/dashboard responsiveness | Run local server; time login and dashboard load | Under 3 seconds locally |
| Notification delivery | Trigger share/download/new-device and refresh immediately | Appears on next request (synchronous in-app creation) |
| Responsive layout | Resize browser to desktop/tablet/mobile widths on dashboard, lockers, documents, sharing, audit | Sidebar collapses, tables scroll, no broken layout |
| Dark/light theme | Toggle theme in header; reload | Dark default; preference persists |
| Supported types/max size visible | Open upload page | Lists PDF, PNG, JPG, TXT, DOCX and max size from setting |
| Empty/error/denied states | Visit empty lists, bad upload, revoked link, expired grant, forbidden preview | Clear human-readable state on each page |

## 6. Sign-off checklist (D6)

- [ ] Automated suite passes: `.venv/bin/pytest -q` (99 passed)
- [ ] `python manage.py check` reports no issues
- [ ] All UC manual cases executed (pass/fail recorded by tester)
- [ ] All MC checks verified (automated or manual)
- [ ] Screenshots/evidence captured for demo flow
- [ ] No local secrets, `db.sqlite3`, test accounts, or `media/` files committed to git
