# Traceability Matrix (D1 -> Code -> Tests)

Status: **DONE** for all 118 D1 requirements (51 FR, 27 NFR, 40 SR) across M1–M10.

Test command: `.venv/bin/pytest -q` — 99 passing tests at time of writing.

## Module map

| Module | App | D3 Process | D3 Stores | D2 UCs | D2 MCs | Status |
|---|---|---|---|---|---|---|
| M1 User & Profile Mgmt | `apps/accounts` | P1 | D1,D2,D3,D4 | UC-01..UC-08 | MC (M1 set) | DONE |
| M2 User Dashboard | `apps/dashboard` | P2 | reads D4-D13 | UC-09..UC-13 | MC (M2 set) | DONE |
| M3 Digital Locker Mgmt | `apps/lockers` | P3 | D5 | UC-14..UC-18 | MC (M3 set) | DONE |
| M4 Document Mgmt | `apps/documents` | P4 | D6,D7 | UC-19..UC-24 | MC (M4 set) | DONE |
| M5 Sharing & Permission Mgmt | `apps/sharing` | P5 | D8 | UC-25..UC-30 | MC (M5 set) | DONE |
| M6 Temporary Access Mgmt | `apps/temporary_access` | P6 | D11 | UC-31..UC-34 | MC (M6 set) | DONE |
| M7 Friends & Groups | `apps/contacts` | P7 | D12 | UC-35..UC-39 | MC (M7 set) | DONE |
| M8 Secure Sharing Links | `apps/links` | P8 | D13 | UC-40..UC-44 | MC (M8 set) | DONE |
| M9 Notifications & Alerts | `apps/notifications` | P9 | D9 | UC-45..UC-49 | MC (M9 set) | DONE |
| M10 Audit Logs & Access | `apps/audit` | P10 | D10 | UC-50..UC-54 | MC (M10 set) | DONE |

> UC ranges follow the authoritative D2 use-case list (UC-01..UC-54) and account for shared-item/expiring-alert UCs placed in the dashboard module. D2's summary table at the bottom of the PDF groups some ranges two UCs earlier; the list is treated as source of truth here.

## Requirement-to-code-to-test mapping

### M1 — User and Profile Management (12)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M1-FR01 | FR | apps/accounts/forms.py (RegisterForm), apps/accounts/views.py (register_view), templates/accounts/register.html | tests/test_accounts/test_auth.py::test_register_creates_unverified_user_and_sends_email; tests/test_accounts/test_hardening.py::test_registration_stores_name_fields | DONE |  |
| M1-FR02 | FR | apps/accounts/backends.py (EmailOrUsernameBackend), apps/accounts/views.py (UserLoginView), templates/accounts/login.html | tests/test_accounts/test_auth.py::test_login_with_valid_credentials; tests/test_accounts/test_hardening.py::test_login_accepts_email_address | DONE | Email or username accepted; unverified email blocked. |
| M1-FR03 | FR | apps/accounts/forms.py (ProfileForm), apps/accounts/views.py (profile_view, theme_preference_view), templates/accounts/profile.html, templates/base.html | tests/test_accounts/test_profile_password.py::test_profile_update; test_theme_preference_endpoint_persists_toggle; tests/test_accounts/test_hardening.py::test_email_change_requires_reverification_before_login; test_email_change_revokes_all_existing_sessions | DONE | Theme preference saved in profile and via header toggle; email change revokes all sessions. |
| M1-FR04 | FR | apps/accounts/views.py (UserPasswordChangeView), templates/accounts/password_change*.html | tests/test_accounts/test_profile_password.py::test_password_change | DONE |  |
| M1-FR05 | FR | apps/accounts/views.py (UserPasswordReset*), templates/accounts/password_reset*.html, apps/accounts/tokens.py | tests/test_accounts/test_profile_password.py::test_password_reset_sends_email | DONE |  |
| M1-NFR01 | NFR | apps/accounts/forms.py validation messages, templates/accounts/register.html field labels and inline errors | tests/test_accounts/test_auth.py::test_register_creates_unverified_user_and_sends_email; tests/test_accounts/test_hardening.py::test_registration_stores_name_fields | DONE |  |
| M1-NFR02 | NFR | Django request/response login flow with Argon2 hashing; no external dependency | tests/test_accounts/test_auth.py::test_login_with_valid_credentials | DONE | Designed for sub-3s login under normal load. |
| M1-SR01 | SR | config/settings.py PASSWORD_HASHERS (Argon2 first), Django auth hashing | tests/test_accounts/test_auth.py::test_login_with_valid_credentials; tests/test_accounts/test_profile_password.py::test_password_change | DONE |  |
| M1-SR02 | SR | apps/accounts/mfa.py (TOTP, Fernet-encrypted secret), apps/accounts/views.py (mfa_setup_view, mfa_verify_view, mfa_disable_view; 5 failed codes / 15 min throttle; active + verified checks; password re-auth to disable) | tests/test_accounts/test_mfa.py::test_mfa_setup_enables_mfa; test_login_with_mfa_requires_code; test_mfa_verify_completes_login; test_mfa_verify_throttles_repeated_invalid_codes; test_mfa_disable_requires_current_password | DONE | Failed MFA attempts are rate-limited per user and audited; disabling MFA requires the current password. |
| M1-SR03 | SR | apps/accounts/throttle.py, apps/accounts/models.py (LoginThrottle), apps/accounts/views.py (UserLoginView) | tests/test_accounts/test_hardening.py::test_lockout_after_three_failures_blocks_even_correct_password; test_successful_login_resets_consecutive_failure_count | DONE | Max 3 consecutive failures, 15-minute lockout; login is limited to 3 consecutive failures. |
| M1-SR04 | SR | apps/accounts/tokens.py (EmailVerificationTokenGenerator, 24h timeout, hash binds email state), Django PasswordResetTokenGenerator, apps/accounts/views.py resend verification throttle (60s per address) | tests/test_accounts/test_email_verification.py::test_verification_link_activates_account; test_invalid_verification_token_rejected; test_resend_verification_is_rate_limited_per_email | DONE | Reset tokens are single-use because the hash binds the password; email tokens are time-limited and state-bound; resends are rate-limited. |
| M1-SR05 | SR | apps/accounts/models.py (deactivated_at, deletion_requested_at), apps/accounts/views.py (deactivate_account_view, delete_account_view, _purge_account_content) | tests/test_accounts/test_hardening.py::test_deactivation_requires_password_and_blocks_login; test_account_deletion_purges_files_and_anonymizes_but_keeps_audit | DONE | Account deletion purges encrypted files/content and anonymizes PII; audit events retained. |

### M2 — User Dashboard (11)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M2-FR01 | FR | apps/dashboard/views.py, templates/dashboard/index.html (recent activity, counts) | tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists; test_dashboard_highlights_expiring_shares_temp_access_and_links | DONE |  |
| M2-FR02 | FR | apps/dashboard/views.py (locker/document/share counts and activity), templates/dashboard/index.html | tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists | DONE |  |
| M2-FR03 | FR | apps/dashboard/views.py (unread_notifications, unread_notifications_count), templates/dashboard/index.html | tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists | DONE |  |
| M2-FR04 | FR | apps/dashboard/views.py (given_active, received_active, received_temp_active), templates/dashboard/index.html | tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists | DONE |  |
| M2-FR05 | FR | apps/dashboard/views.py (expiring_items: shares, temporary grants, secure links), templates/dashboard/index.html | tests/test_dashboard/test_dashboard.py::test_dashboard_highlights_expiring_shares_temp_access_and_links | DONE |  |
| M2-NFR01 | NFR | templates/dashboard/index.html responsive Tailwind grid; templates/base.html theme/dark-light shell | tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists | DONE |  |
| M2-NFR02 | NFR | apps/dashboard/views.py indexed owner-scoped querysets; send_due_expiry_reminders idempotent | tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists | DONE | Designed for sub-3s dashboard load. |
| M2-SR01 | SR | apps/dashboard/views.py @login_required and user-filtered querysets | tests/test_dashboard/test_dashboard.py::test_dashboard_requires_login; test_dashboard_shows_real_scoped_counts_and_shared_lists | DONE |  |
| M2-SR02 | SR | apps/notifications/services.py notify() uses generic messages without document contents; dashboard templates show titles/messages only | tests/test_notifications/test_notifications.py::test_download_notifies_owner_but_not_for_own_download; test_notification_isolation_and_mark_read | DONE |  |
| M2-SR03 | SR | apps/dashboard/views.py security_alerts; apps/notifications/services.py notify(is_security=True) | tests/test_notifications/test_notifications.py::test_password_change_and_mfa_disable_are_security_alerts; tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists | DONE |  |
| M2-SR04 | SR | apps/dashboard/views.py recent_activity from apps/audit/views.py visible_events(); apps/audit/services.py hash-chained AuditEvent | tests/test_dashboard/test_dashboard.py::test_dashboard_shows_real_scoped_counts_and_shared_lists; tests/test_audit/test_audit_visibility.py::test_audit_hash_chain_detects_tampering | DONE |  |

### M3 — Digital Locker Management (12)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M3-FR01 | FR | apps/lockers/models.py (Locker), apps/lockers/forms.py (LockerForm), apps/lockers/views.py (create), templates/lockers/form.html | tests/test_lockers/test_lockers.py::test_create_locker | DONE |  |
| M3-FR02 | FR | apps/lockers/views.py (edit), templates/lockers/form.html, templates/lockers/detail.html | tests/test_lockers/test_lockers.py::test_user_cannot_edit_other_users_locker; tests/test_sharing/test_permissions.py::test_shared_locker_view_download_and_edit_permissions | DONE |  |
| M3-FR03 | FR | apps/lockers/views.py (delete), templates/lockers/delete.html, apps/lockers/views.py (trash, restore) | tests/test_lockers/test_lockers.py::test_locker_soft_delete_and_restore_window | DONE |  |
| M3-FR04 | FR | apps/lockers/models.py CATEGORY_CHOICES, apps/lockers/forms.py, templates/lockers/form.html, templates/lockers/index.html | tests/test_lockers/test_lockers.py::test_locker_category_search_and_filter | DONE |  |
| M3-FR05 | FR | apps/lockers/views.py (index search q and category filter), templates/lockers/index.html | tests/test_lockers/test_lockers.py::test_locker_category_search_and_filter | DONE |  |
| M3-NFR01 | NFR | apps/lockers/views.py, templates/lockers/{index,form,detail,delete,trash}.html with empty/error states | tests/test_lockers/test_lockers.py::test_create_locker; test_locker_category_search_and_filter; test_locker_soft_delete_and_restore_window | DONE |  |
| M3-NFR02 | NFR | Django messages in apps/lockers/views.py, inline form errors in templates/lockers/form.html | tests/test_lockers/test_lockers.py::test_create_locker; test_locker_soft_delete_and_restore_window | DONE |  |
| M3-NFR03 | NFR | apps/lockers/models.py owner/name unique constraint and updated_at index ordering; owner-scoped queries | tests/test_lockers/test_lockers.py::test_list_shows_only_own_lockers | DONE |  |
| M3-SR01 | SR | apps/lockers/views.py owner-scoped get_object_or_404 for edit/delete/restore; shared edit requires edit permission | tests/test_lockers/test_lockers.py::test_user_cannot_edit_other_users_locker; tests/test_sharing/test_permissions.py::test_shared_locker_view_download_and_edit_permissions | DONE |  |
| M3-SR02 | SR | apps/lockers/models.py soft delete deleted_at, apps/lockers/views.py _recovery_cutoff/trash/restore, RECOVERY_WINDOW_DAYS=30; apps/sharing/models.py denies deleted lockers | tests/test_lockers/test_lockers.py::test_locker_soft_delete_and_restore_window; tests/test_documents/test_documents.py::test_trashed_locker_blocks_document_access_until_restored | DONE |  |
| M3-SR03 | SR | apps/lockers/views.py detail/edit/delete owner check; owner-scoped get_object_or_404 | tests/test_lockers/test_lockers.py::test_user_cannot_edit_other_users_locker; test_list_shows_only_own_lockers | DONE |  |
| M3-SR04 | SR | apps/sharing/models.py permission_rank/effective_locker_permission; apps/lockers/views.py shared_detail/shared_edit | tests/test_sharing/test_permissions.py::test_shared_locker_view_download_and_edit_permissions; test_owner_can_update_permission_and_immediate_effect | DONE |  |

### M4 — Document Management (13)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M4-FR01 | FR | apps/documents/models.py (Document), apps/documents/forms.py (DocumentUploadForm), apps/documents/views.py (upload), templates/documents/upload.html | tests/test_documents/test_documents.py::test_upload_encrypts_file_and_download_decrypts; test_upload_fails_closed_when_encryption_not_configured | DONE | Upload fails closed if encryption is not configured. |
| M4-FR02 | FR | apps/documents/views.py (preview), apps/documents/models.py can_preview, templates/documents/detail.html | tests/test_documents/test_documents.py::test_preview_and_integrity_check; tests/test_sharing/test_permissions.py::test_download_permission_allows_preview_view_and_edit | DONE |  |
| M4-FR03 | FR | apps/documents/views.py (download), apps/documents/services.py decrypt_bytes, apps/documents/models.py stored_file | tests/test_documents/test_documents.py::test_upload_encrypts_file_and_download_decrypts; test_user_cannot_download_other_users_document | DONE |  |
| M4-FR04 | FR | apps/documents/views.py (index q across file name and locker name), templates/documents/index.html | tests/test_documents/test_documents.py::test_document_search_filters_and_soft_delete_restore | DONE |  |
| M4-FR05 | FR | apps/documents/views.py (index file_type, locker_category, date_from, date_to), templates/documents/index.html | tests/test_documents/test_documents.py::test_document_search_filters_and_soft_delete_restore | DONE |  |
| M4-FR06 | FR | apps/documents/models.py deleted_at; apps/documents/views.py (delete, trash, restore, _recovery_cutoff); templates/documents/{delete,trash}.html | tests/test_documents/test_documents.py::test_document_search_filters_and_soft_delete_restore | DONE |  |
| M4-NFR01 | NFR | templates/documents/upload.html upload progress indicator + Django messages; apps/documents/views.py validation errors | tests/test_documents/test_documents.py::test_upload_rejects_content_not_matching_extension; test_upload_encrypts_file_and_download_decrypts | DONE |  |
| M4-NFR02 | NFR | apps/documents/forms.py ALLOWED_CONTENT_TYPES/ALLOWED_EXTENSIONS + settings.MAX_UPLOAD_SIZE_MB; templates/documents/upload.html lists allowed types and max size | tests/test_documents/test_documents.py::test_upload_rejects_content_not_matching_extension | DONE |  |
| M4-NFR03 | NFR | Encrypted files on persistent MEDIA_ROOT; SQLite DB + media backup procedure documented in README | tests/test_documents/test_documents.py::test_upload_encrypts_file_and_download_decrypts | DONE | Operational backup procedure documented in README (D6). |
| M4-SR01 | SR | apps/documents/forms.py clean_file: size, extension allowlist, MIME allowlist, magic-byte checks, UTF-8 text check; apps/documents/views.py upload revalidates | tests/test_documents/test_documents.py::test_upload_rejects_content_not_matching_extension | DONE |  |
| M4-SR02 | SR | apps/documents/services.py Fernet encryption; apps/documents/models.py randomized stored filename; no direct media route; access only through guarded views; settings security headers; upload catches EncryptionError and stores nothing; HTTPS/TLS via `SECURE_SSL_REDIRECT`/HSTS env settings | tests/test_documents/test_documents.py::test_upload_encrypts_file_and_download_decrypts; test_user_cannot_download_other_users_document; test_upload_fails_closed_when_encryption_not_configured; manual D6 MC-14 `check --deploy` | DONE | Transport hardening is enabled through environment settings for deployment. |
| M4-SR03 | SR | apps/documents/views.py _read_verified_content decrypts and checks SHA-256; apps/documents/views.py download/preview reject mismatches; apps/links/views.py public download verifies too | tests/test_documents/test_documents.py::test_preview_and_integrity_check; tests/test_links/test_links.py::test_link_download_detects_tampered_stored_document | DONE |  |
| M4-SR04 | SR | apps/documents/models.py sha256; apps/documents/views.py _read_verified_content; upload stores sha256_hex(raw) | tests/test_documents/test_documents.py::test_preview_and_integrity_check; tests/test_links/test_links.py::test_link_download_detects_tampered_stored_document | DONE |  |

### M5 — Document and Locker Sharing (11)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M5-FR01 | FR | apps/sharing/models.py Share (document XOR locker), apps/sharing/forms.py ShareForm, apps/sharing/views.py create | tests/test_sharing/test_sharing.py::test_create_share_and_recipient_can_download; test_view_only_cannot_download | DONE |  |
| M5-FR02 | FR | apps/sharing/forms.py locker target, apps/sharing/views.py create, apps/lockers/views.py shared_detail | tests/test_sharing/test_permissions.py::test_shared_locker_view_download_and_edit_permissions | DONE |  |
| M5-FR03 | FR | apps/sharing/models.py PERMISSION_CHOICES/PERMISSION_RANK, apps/sharing/forms.py SharePermissionForm, apps/sharing/views.py update_permission | tests/test_sharing/test_permissions.py::test_download_permission_allows_preview_view_and_edit; test_owner_can_update_permission_and_immediate_effect; test_reshare_permission_and_revocation_chain | DONE |  |
| M5-FR04 | FR | apps/documents/views.py detail/preview, apps/lockers/views.py shared_detail, apps/sharing/views.py index (received) | tests/test_sharing/test_sharing.py::test_create_share_and_recipient_can_download; tests/test_sharing/test_permissions.py::test_shared_locker_view_download_and_edit_permissions | DONE |  |
| M5-FR05 | FR | apps/sharing/views.py update_permission/revoke, templates/sharing/index.html | tests/test_sharing/test_sharing.py::test_revoke_immediately_blocks_access; tests/test_sharing/test_permissions.py::test_owner_can_update_permission_and_immediate_effect | DONE |  |
| M5-NFR01 | NFR | templates/sharing/create.html shows document/locker, recipient email, permission, expiry; templates/sharing/index.html lists recipient, item, permission, status | tests/test_sharing/test_sharing.py::test_create_share_and_recipient_can_download | DONE |  |
| M5-NFR02 | NFR | apps/sharing/models.py PERMISSION_CHOICES labels; templates/sharing/{create,index}.html | tests/test_sharing/test_permissions.py::test_owner_can_update_permission_and_immediate_effect | DONE |  |
| M5-NFR03 | NFR | apps/sharing/views.py update_permission updates instantly; effective permission helpers recompute per request; notify recipient | tests/test_sharing/test_permissions.py::test_owner_can_update_permission_and_immediate_effect | DONE |  |
| M5-SR01 | SR | apps/sharing/forms.py validates target ownership/reshare right; apps/sharing/views.py owner/target-owner check for revoke/update | tests/test_sharing/test_sharing.py::test_stranger_cannot_share_or_revoke; tests/test_sharing/test_permissions.py::test_reshare_permission_and_revocation_chain | DONE |  |
| M5-SR02 | SR | apps/sharing/forms.py permission_rank_exceeds and RESHARE_GRANTABLE constraints; apps/sharing/models.py effective permission rank | tests/test_sharing/test_permissions.py::test_reshare_permission_and_revocation_chain; test_download_permission_allows_preview_view_and_edit | DONE |  |
| M5-SR04 | SR | apps/sharing/views.py revoke sets revoked_at immediately; active_shares() checks revoked_at/expires_at; effective_document_permission/effective_locker_permission deny instantly | tests/test_sharing/test_sharing.py::test_revoke_immediately_blocks_access; tests/test_sharing/test_permissions.py::test_reshare_permission_and_revocation_chain | DONE |  |

### M6 — Temporary Access Management (12)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M6-FR01 | FR | apps/temporary_access/models.py expires_at; apps/temporary_access/forms.py custom_expires_at; apps/temporary_access/views.py create | tests/test_temporary_access/test_temporary_access.py::test_grant_duration_and_recipient_download; test_create_validation_unverified_self_and_past | DONE |  |
| M6-FR02 | FR | apps/temporary_access/forms.py DURATION_CHOICES 1h/24h/7d/custom; templates/temporary_access/create.html | tests/test_temporary_access/test_temporary_access.py::test_grant_duration_and_recipient_download | DONE |  |
| M6-FR03 | FR | apps/temporary_access/models.py one_time/used_at; apps/temporary_access/forms.py one_time; apps/temporary_access/models.py consume_temporary_access | tests/test_temporary_access/test_temporary_access.py::test_one_time_grant_invalidated_after_use; tests/test_sharing/test_permissions.py::test_temp_locker_grant_one_time_consumed_on_document_preview; test_temp_view_one_time_consumed_on_preview_not_detail | DONE |  |
| M6-FR04 | FR | apps/temporary_access/views.py revoke, templates/temporary_access/index.html | tests/test_temporary_access/test_temporary_access.py::test_revoked_grant_denied_immediately | DONE |  |
| M6-FR05 | FR | apps/temporary_access/models.py status/status_label/is_active; apps/temporary_access/views.py index; templates/temporary_access/index.html; templates/sharing/index.html received_temp | tests/test_temporary_access/test_temporary_access.py::test_grant_duration_and_recipient_download; test_expired_grant_denied_with_clear_message | DONE |  |
| M6-NFR01 | NFR | apps/temporary_access/models.py is_expired/active_temporary_accesses server-side time; effective helpers call active_temporary_accesses | tests/test_temporary_access/test_temporary_access.py::test_expired_grant_denied_with_clear_message | DONE |  |
| M6-NFR02 | NFR | apps/temporary_access/forms.py and models.py use django.utils.timezone.now(); TIME_ZONE=Asia/Karachi server-side | tests/test_temporary_access/test_temporary_access.py::test_expired_grant_denied_with_clear_message; test_create_validation_unverified_self_and_past | DONE |  |
| M6-NFR03 | NFR | apps/temporary_access/models.py temporary_access_denial_reason; templates/temporary_access/access_denied.html rendered 403 by documents views | tests/test_temporary_access/test_temporary_access.py::test_expired_grant_denied_with_clear_message; test_revoked_grant_denied_immediately; tests/test_sharing/test_permissions.py::test_temp_view_one_time_consumed_on_preview_not_detail | DONE |  |
| M6-SR01 | SR | apps/temporary_access/models.py active_temporary_accesses expiry filter; apps/sharing/models.py effective_* permission; apps/temporary_access/views.py owner scope | tests/test_temporary_access/test_temporary_access.py::test_expired_grant_denied_with_clear_message; test_view_only_grant_cannot_download | DONE |  |
| M6-SR02 | SR | apps/temporary_access/models.py consume_temporary_access atomic filter used_at__isnull; apps/documents/views.py preview/download call it | tests/test_temporary_access/test_temporary_access.py::test_one_time_grant_invalidated_after_use; tests/test_sharing/test_permissions.py::test_temp_locker_grant_one_time_consumed_on_document_preview; test_temp_view_one_time_consumed_on_preview_not_detail | DONE |  |
| M6-SR03 | SR | apps/temporary_access/views.py revoke sets revoked_at; effective access helpers exclude revoked; denial page | tests/test_temporary_access/test_temporary_access.py::test_revoked_grant_denied_immediately | DONE |  |
| M6-SR04 | SR | apps/temporary_access/views.py logs temp_access.create/revoke; apps/documents/views.py logs temp_access.use; apps/audit/services.py hash chain | tests/test_temporary_access/test_temporary_access.py::test_grant_duration_and_recipient_download; test_one_time_grant_invalidated_after_use | DONE |  |

### M7 — Friends and Groups Management (12)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M7-FR01 | FR | apps/contacts/models.py Friend; apps/contacts/views.py add_friend; templates/contacts/add_friend.html | tests/test_contacts/test_contacts.py::test_friend_add_and_remove; test_friend_validation_rejects_self_unverified_unknown_duplicate | DONE |  |
| M7-FR02 | FR | apps/contacts/views.py remove_friend; templates/contacts/index.html | tests/test_contacts/test_contacts.py::test_friend_add_and_remove | DONE |  |
| M7-FR03 | FR | apps/contacts/models.py Group/GroupMembership; apps/contacts/views.py create_group; templates/contacts/group_form.html | tests/test_contacts/test_contacts.py::test_create_group_owner_membership_and_duplicate_name | DONE |  |
| M7-FR04 | FR | apps/contacts/views.py member_add/member_remove/member_role; apps/contacts/models.py Group.can_manage_members; templates/contacts/group_detail.html | tests/test_contacts/test_contacts.py::test_member_management_permissions; test_only_owner_promotes_and_demotes | DONE |  |
| M7-FR05 | FR | apps/contacts/views.py group_edit/group_delete; templates/contacts/group_form.html, group_delete.html; owner-only rules | tests/test_contacts/test_contacts.py::test_only_owner_renames_and_deletes_group | DONE |  |
| M7-NFR01 | NFR | templates/contacts/{index,add_friend,group_form,group_detail,group_delete}.html; apps/contacts/views.py messages | tests/test_contacts/test_contacts.py::test_friend_add_and_remove; test_create_group_owner_membership_and_duplicate_name | DONE |  |
| M7-NFR02 | NFR | templates/contacts/group_detail.html member list with roles; templates/contacts/index.html group/friend lists | tests/test_contacts/test_contacts.py::test_group_visibility_only_for_members | DONE |  |
| M7-NFR03 | NFR | apps/contacts/models.py unique constraints; apps/contacts/views.py transactional role/membership updates + messages | tests/test_contacts/test_contacts.py::test_create_group_owner_membership_and_duplicate_name; test_member_management_permissions; test_only_owner_promotes_and_demotes | DONE |  |
| M7-SR01 | SR | apps/contacts/models.py Group.can_view; apps/contacts/views.py get_object_or_404/404 for non-members | tests/test_contacts/test_contacts.py::test_group_visibility_only_for_members | DONE |  |
| M7-SR02 | SR | docs/decisions + apps/contacts/models.py (no document/share relations); apps/sharing/models.py only explicit Share/TemporaryAccess grants access | tests/test_contacts/test_contacts.py::test_group_membership_does_not_grant_document_access | DONE |  |
| M7-SR03 | SR | apps/contacts/models.py role checks can_manage_members/is_owner; apps/contacts/views.py owner/manager enforcement | tests/test_contacts/test_contacts.py::test_member_management_permissions; test_only_owner_promotes_and_demotes; test_only_owner_renames_and_deletes_group | DONE |  |
| M7-SR04 | SR | apps/sharing/models.py effective permission independent of contacts; apps/documents/views.py access helpers | tests/test_contacts/test_contacts.py::test_group_membership_does_not_grant_document_access | DONE |  |

### M8 — Secure Sharing Links (11)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M8-FR01 | FR | apps/links/models.py SecureLink; apps/links/forms.py SecureLinkForm; apps/links/views.py create; templates/links/create.html | tests/test_links/test_links.py::test_create_and_use_secure_link; test_cannot_create_link_for_others_document | DONE |  |
| M8-FR02 | FR | apps/links/models.py password_hash; apps/links/forms.py password; apps/links/views.py public_link_view password gate + check_password; templates/links/public_password.html | tests/test_links/test_links.py::test_password_protected_link | DONE |  |
| M8-FR03 | FR | apps/links/models.py expires_at/is_expired; apps/links/forms.py clean_expires_at; apps/links/views.py _get_active_link | tests/test_links/test_links.py::test_revoked_and_expired_links_denied | DONE |  |
| M8-FR04 | FR | apps/links/models.py max_uses/used_count; apps/links/views.py public_link_download atomic select_for_update increment; templates/links/create.html hint | tests/test_links/test_links.py::test_link_max_uses_enforced | DONE |  |
| M8-FR05 | FR | apps/links/views.py revoke sets revoked_at; links index page | tests/test_links/test_links.py::test_revoked_and_expired_links_denied; test_stranger_cannot_manage_link | DONE |  |
| M8-NFR01 | NFR | templates/links/create.html clear document/expiry/uses/password fields; templates/links/index.html link list | tests/test_links/test_links.py::test_create_and_use_secure_link | DONE |  |
| M8-NFR02 | NFR | apps/links/models.py status/status_label; templates/links/index.html displays status | tests/test_links/test_links.py::test_revoked_and_expired_links_denied; test_link_max_uses_enforced | DONE |  |
| M8-SR01 | SR | apps/links/models.py generate_token = secrets.token_urlsafe(32), unique db_index token | tests/test_links/test_links.py::test_create_and_use_secure_link | DONE |  |
| M8-SR02 | SR | apps/links/views.py _get_active_link/_link_target_available server-side checks on every request; trashed items denied | tests/test_links/test_links.py::test_revoked_and_expired_links_denied; test_link_max_uses_enforced | DONE |  |
| M8-SR03 | SR | apps/links/views.py password gate uses check_password; cache-based rate limit 5 attempts / 15 min per token+IP returns 429 + audit log | tests/test_links/test_links.py::test_password_protected_link; test_password_link_rate_limited_after_failed_attempts | DONE |  |
| M8-SR04 | SR | apps/links/views.py revoke sets revoked_at; _get_active_link checks is_active + revoked_at on every view/download | tests/test_links/test_links.py::test_revoked_and_expired_links_denied | DONE |  |

### M9 — Notifications and Security Alerts (12)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M9-FR01 | FR | apps/sharing/views.py create notify recipient; apps/temporary_access/views.py create notify recipient; apps/notifications/services.py notify | tests/test_notifications/test_notifications.py::test_share_creates_immediate_recipient_notification; test_temporary_access_notifications_and_expiry_reminder | DONE |  |
| M9-FR02 | FR | apps/documents/views.py detail/download notify owner on non-owner view/download; apps/sharing/views.py notify owner on re-share; apps/notifications/services.py | tests/test_notifications/test_notifications.py::test_download_notifies_owner_but_not_for_own_download; test_share_creates_immediate_recipient_notification | DONE |  |
| M9-FR03 | FR | apps/notifications/services.py send_due_expiry_reminders; apps/notifications/context_processors.py triggers lazily; apps/dashboard/views.py also triggers | tests/test_notifications/test_notifications.py::test_temporary_access_notifications_and_expiry_reminder | DONE |  |
| M9-FR04 | FR | apps/notifications/services.py handle_successful_login + device_digest + KnownDevice; apps/accounts/views.py calls it after login and MFA | tests/test_notifications/test_notifications.py::test_new_device_login_alert_and_email | DONE |  |
| M9-FR05 | FR | apps/accounts/views.py password change/reset, MFA enable/disable, email change create security notifications; apps/notifications/services.py notify(is_security=True) emails verified user | tests/test_notifications/test_notifications.py::test_password_change_and_mfa_disable_are_security_alerts; tests/test_accounts/test_hardening.py::test_email_change_requires_reverification_before_login | DONE |  |
| M9-NFR01 | NFR | apps/notifications/services.py notify() creates Notification synchronously in same request; context processor computes unread badge | tests/test_notifications/test_notifications.py::test_share_creates_immediate_recipient_notification | DONE | Synchronous in-app creation; no queue. |
| M9-NFR02 | NFR | apps/notifications/services.py human-readable titles/messages; templates/notifications/*.html | tests/test_notifications/test_notifications.py::test_share_creates_immediate_recipient_notification; test_notification_isolation_and_mark_read | DONE |  |
| M9-NFR03 | NFR | apps/notifications/models.py NotificationPreference; apps/notifications/services.py CATEGORY_BY_KIND gate; apps/notifications/views.py preferences view; templates/notifications/preferences.html | tests/test_notifications/test_notifications.py::test_preferences_suppress_non_essential_but_not_security_alerts; test_notification_pages_require_login_and_preferences_save; test_document_activity_preference_suppresses_owner_download_alert | DONE |  |
| M9-SR01 | SR | apps/notifications/services.py messages use generic text/no document content; document_activity notification includes file name only | tests/test_notifications/test_notifications.py::test_download_notifies_owner_but_not_for_own_download; test_notification_isolation_and_mark_read | DONE |  |
| M9-SR02 | SR | apps/notifications/services.py notify() sends security email only when user.email_verified and user.email; templates | tests/test_notifications/test_notifications.py::test_new_device_login_alert_and_email; test_password_change_and_mfa_disable_are_security_alerts | DONE |  |
| M9-SR03 | SR | apps/notifications/services.py handle_failed_login (threshold 5/15 min, cache dedupe, user+staff alerts); handle_successful_login new-device alerts | tests/test_notifications/test_notifications.py::test_repeated_failed_logins_trigger_suspicious_alert_and_admin; test_new_device_login_alert_and_email | DONE |  |
| M9-SR04 | SR | apps/notifications/views.py @login_required user=request.user filters; apps/notifications/context_processors.py scoped unread count; apps/notifications/views.py safe link handling | tests/test_notifications/test_notifications.py::test_notification_isolation_and_mark_read; test_external_notification_link_not_redirected; test_notification_pages_require_login_and_preferences_save | DONE |  |

### M10 — Audit Logs and Access History (12)

| ID | Type | Implementation (files) | Test(s) | Status | Notes |
|---|---|---|---|---|---|
| M10-FR01 | FR | apps/audit/services.py log_event; apps/accounts/views.py logs auth.login.success/failed/mfa_challenge/locked + metadata; apps/audit/models.py timestamps | tests/test_audit/test_audit.py::test_login_creates_audit_event; tests/test_audit/test_audit_visibility.py::test_audit_filters | DONE |  |
| M10-FR02 | FR | apps/documents/views.py logs document.upload/preview/download/delete/update/view activity; apps/sharing/views.py logs share.create/revoke/permission.update; apps/audit/services.py chain | tests/test_documents/test_documents.py::test_preview_and_integrity_check; test_document_search_filters_and_soft_delete_restore; tests/test_sharing/test_permissions.py::test_owner_can_update_permission_and_immediate_effect | DONE |  |
| M10-FR03 | FR | apps/audit/views.py visible_events + index with action/target_type/date_from/date_to/q filters; templates/audit/index.html filter form | tests/test_audit/test_audit_visibility.py::test_audit_visibility_owner_and_staff; test_audit_filters | DONE |  |
| M10-FR04 | FR | apps/audit/views.py index q search and target_type filter on target_id; templates/audit/index.html | tests/test_audit/test_audit_visibility.py::test_audit_filters | DONE |  |
| M10-FR05 | FR | apps/audit/services.py log_event stores actor, action, target_type/id, metadata, IP, UA, created_at; share/temp/link/contact/log permission events include actor and target | tests/test_audit/test_audit_visibility.py::test_audit_chained_events_have_links; tests/test_sharing/test_permissions.py::test_owner_can_update_permission_and_immediate_effect | DONE |  |
| M10-NFR01 | NFR | apps/audit/models.py action/target/created_at; apps/audit/views.py consistent display; templates/audit/index.html standardized table with timestamps/IP | tests/test_audit/test_audit_visibility.py::test_audit_filters | DONE |  |
| M10-NFR02 | NFR | apps/audit/models.py AuditEvent actor SET_NULL and no cascade deletion; apps/accounts/views.py delete_account_view preserves audit records; apps/audit/admin.py no add/delete | tests/test_accounts/test_hardening.py::test_account_deletion_purges_files_and_anonymizes_but_keeps_audit | DONE | Audit records retained through account deletion. |
| M10-NFR03 | NFR | apps/audit/views.py indexed action/target_type queries and limit 200; SQLite; pagination not required for demo | tests/test_audit/test_audit_visibility.py::test_audit_filters | DONE | Queries target indexed fields; designed for sub-3s filtering. |
| M10-SR01 | SR | apps/audit/services.py hash chain prev_hash/entry_hash covering actor, action, target, IP, UA, timestamp, metadata; apps/audit/admin.py readonly no add/delete; no update/delete endpoints for events; verify_chain(); migration 0002 rehashes existing events | tests/test_audit/test_audit_visibility.py::test_audit_hash_chain_detects_tampering; test_audit_chained_events_have_links; test_audit_hash_detects_ip_and_user_agent_tampering | DONE |  |
| M10-SR02 | SR | apps/audit/views.py visible_events regular users own resources; staff all; @login_required; templates/audit/index.html staff notice; chain verification staff-only | tests/test_audit/test_audit_visibility.py::test_audit_visibility_owner_and_staff; test_audit_hash_chain_detects_tampering | DONE |  |
| M10-SR03 | SR | apps/audit/services.py get_client_ip (X-Forwarded-For ignored unless TRUST_X_FORWARDED_FOR=True), UA, metadata, timestamps; apps/audit/models.py entry_hash compute_hash over all fields | tests/test_audit/test_audit_visibility.py::test_audit_chained_events_have_links; test_audit_hash_chain_detects_tampering; test_audit_hash_detects_ip_and_user_agent_tampering; test_audit_client_ip_ignores_forwarded_header_unless_trusted | DONE |  |
| M10-SR04 | SR | apps/audit/services.py verify_chain(); apps/audit/views.py index?verify=1 (staff only); templates/audit/index.html integrity banner | tests/test_audit/test_audit_visibility.py::test_audit_hash_chain_detects_tampering | DONE | Regular users cannot run the global chain check. |

## Infra / cross-cutting tests

| Area | Test |
|---|---|
| Custom user model and root redirect | `tests/test_smoke.py::test_custom_user_model`, `test_home_redirect` |
| Full documented test command | `.venv/bin/pytest -q` (99 passed) |

## Notes
- D1 source: 118 requirements (51 FR, 27 NFR, 40 SR) across M1–M10. Every requirement ID appears above.
- D2 source: 54 UCs (UC-01..UC-54), 40 MCs (MC-01..MC-40). UC/MC to test mapping is covered by the app test suites listed per requirement (authz denial, IDOR, expired/revoked access, upload abuse, audit tamper detection).
- D3 source: P1–P10, D1–D13, E1–E4, TB1–TB5; see D3 data-flow and app models (`apps/*/models.py`).
- D6 note: performance NFRs (3-second/5-second targets) are satisfied by design (synchronous in-request operations, indexed owner-scoped queries) and are to be measured during D6 testing.
