# Frontend Audit — Secure Digital Locker (DigiLocker)

**Phase:** 1 (Audit only — no application files modified)
**Date:** 2026-12-31
**Repository:** `mughal1586/DigiLocker` (`main` @ `0818f9a`)
**Scope:** All Django templates, base styles, inline JavaScript, theme system, and every accessible route in dark and light themes at desktop (1440×900), tablet (768×1024), and mobile (390×844).
**Method:** Static template/view inspection + automated Chromium (Playwright) sweep of 225 page loads (45 URLs × 5 theme/viewport combinations), computed-style/WCAG contrast checks, and interactive browser tests. Findings are tagged **[Browser-verified]** or **[Static-only]** so nothing is claimed as tested unless it was actually exercised.

---

## 1. Executive Summary

The application has a coherent, modern-looking Django + Tailwind UI shell with working dark/light theme switching, consistent card/form/button primitives, no viewport-level horizontal overflow at any tested width, and clean CSRF coverage across all 45 POST forms. Basic interactions (theme toggle and persistence for both authenticated and anonymous users, mobile drawer, login password reveal, login/register validation errors, document search empty state) work.

However, **the frontend is not yet reliable or production-ready**:

- **2 Critical defects** break whole user journeys: three anonymous templates render into the wrong `{% block %}` in `base.html`, leaving the **MFA login verification step completely blank** (MFA-enabled users cannot sign in), plus blank public-link document and denial pages.
- **8 High defects** include broken audit verification/filter URLs, wrong filter options, an undefined `reason` on link-denial pages, an undefined `is_owner` on document deletion, mislabeled table columns, unreachable permission-update UI, blank locker-only grants in Temporary Access, and undefined `.btn-brand` on Restore buttons.
- **Production risk:** Tailwind is loaded from the Play CDN on every page (console warning on 215/225 loads), with no compiled CSS, no local `static/` assets, and no build step. `docs/DECISIONS.md` and `AGENTS.md` claim Alpine.js + HTMX, neither of which exists in the code.
- **Repeated inconsistency patterns** drive most of the visual debt: duplicated page titles (topbar + `<h1>` on 16 pages), duplicated desktop/mobile nav markup, hand-rolled alerts/buttons instead of shared classes, and a fragile light-mode CSS whitelist that misses 12 color utility tokens.
- **Accessibility gaps:** hover-only action buttons that are invisible to keyboard focus and touch, icon-only links without `aria-label`, no authored `:focus-visible` rule, no `scope` on table headers, missing `<label for>` on 2 inputs, low-contrast 11px captions in dark mode (3.54–3.71:1; one 2.33:1 outlier), and mobile touch targets as small as 17–31px.
- **Missing screen states:** no confirmation modal, no toast component, and no loading/spinner/`aria-busy`/`aria-live` state anywhere, despite `docs/UI-GUIDE.md` requiring them.

**Verdict:** Stabilize functional defects and component consistency first (Phase 2A), then execute a token-driven premium fintech + digital vault redesign (Phase 2B). Do not redesign over the current broken routes.

### What is working (verified)
| Area | Evidence |
|---|---|
| CSRF on POST forms | All 45 POST forms include `{% csrf_token %}`; no `<a href>` or GET form targets a `@require_POST` view **[Static-only]** |
| URL resolution | All 66 `{% url %}` names resolve across app URLconf files **[Static-only]** |
| Theme toggle + persistence | `theme_toggle_desktop`, `theme_toggle_anonymous`: dark→light, `localStorage` updated, `aria-pressed` updated, survives reload; authenticated toggle also POSTs `accounts:theme` |
| Mobile drawer | `mobile_menu`: opens with 10 links, closes and navigates to `/contacts/` |
| Login password reveal | `login_password_toggle`: `type` password→text, `aria-pressed` true |
| Form validation | `register_validation_errors`: 5 inline "This field is required." messages; `login_invalid_error` displays invalid-credentials message |
| Search empty state | `documents_search_empty_state`: empty state rendered for `?q=nonexistent-term` |
| Viewport overflow | 0/225 page loads had `document.scrollWidth > innerWidth` at 1440, 768, or 390px |
| Unstyled Django widgets | `transparentControls`: 0 on all 225 loads (global input/select/textarea CSS works in both themes) |
| Label coverage | `unlabeledControls`: 0 for all `id`-bearing inputs (two hand-rolled inputs lack `id` + `<label for>`, see §8) |

---

## 2. Complete Page Inventory

49 `.html` files total: `templates/base.html`, `templates/partials/form_nonfield_errors.html` (only shared partial), and **47 page templates** (37 use `{% block content %}`, 10 use `{% block unauth_content %}`). `static/` contains only three `.gitkeep` files — no CSS, JS, or images.

### Authenticated app shell (uses `{% block content %}`)
| App | Templates / routes |
|---|---|
| Dashboard | `dashboard/index.html` → `/dashboard/` |
| Lockers | `lockers/index.html` (`/lockers/`), `create/` `form.html`, `<pk>/` `detail.html`, `<pk>/edit/` `form.html`, `<pk>/delete/` `delete.html`, `trash/` `trash.html`, `<pk>/shared/` `shared_detail.html` |
| Documents | `documents/index.html` (`/documents/`), `upload/` `upload.html`, `<pk>/` `detail.html`, `<pk>/edit/` `edit.html`, `<pk>/delete/` `delete.html`, `trash/` `trash.html`; non-page responses `<pk>/preview/`, `<pk>/download/`, `<pk>/restore/`, `<pk>/trash/`, `<pk>/purge/` |
| Sharing | `sharing/index.html` (`/sharing/`), `create/` `create.html`; POST-only revoke/permission endpoints |
| Temporary Access | `temporary_access/index.html` (`/temporary-access/`), `create/` `create.html`; POST-only revoke endpoint |
| Links | `links/index.html` (`/links/`), `create/` `create.html`; POST-only revoke endpoint |
| Contacts | `contacts/index.html` (`/contacts/`), `friends/add/` `add_friend.html`, `groups/create/` + `<pk>/edit/` `group_form.html`, `groups/<pk>/` `group_detail.html`, `groups/<pk>/delete/` `group_delete.html`; POST-only remove-friend / add-member / remove-member / promote / demote |
| Notifications | `notifications/index.html` (`/notifications/`), `preferences/` `preferences.html`; POST-only mark-read / mark-all-read |
| Audit | `audit/index.html` (`/audit/`, `?verify=1`, GET filters) |
| Accounts | `accounts/profile.html` (`/accounts/profile/`), `password/change/` `password_change.html`, `password/change/done/` `password_change_done.html`, `mfa/setup/` `mfa_setup.html`, `deactivate/` `deactivate.html`, `delete/` `delete_account.html`, `mfa/verify/` **`mfa_verify.html` (rendered anonymously — broken, see F1)**, `temporary_access/access_denied.html` (403 for logged-in users, correct `content` block) |

### Anonymous / public shell (uses `{% block unauth_content %}`)
| Templates / routes |
|---|
| `accounts/login.html` (`/accounts/login/`), `accounts/register.html` (`/accounts/register/`), `accounts/password/reset.html` (`/accounts/password/reset/`), `password_reset_done.html`, `password_reset_confirm.html`, `password_reset_complete.html`, `accounts/resend_verification.html` (`/accounts/verify-email/resend/`), `accounts/verify_email_sent.html` and `accounts/verify_email_invalid.html` (rendered as responses to register/resend and `verify-email/<uidb64>/<token>/`, not standalone URLs) |
| `links/public_password.html` (`/s/<token>/` when password-protected — **correct block**) |
| **`links/public_document.html`** (`/s/<token>/` after password unlock or for non-password links — **broken, see F1**) |
| **`links/public_denied.html`** (`/s/<token>/` invalid/expired/revoked, HTTP 404 — **broken, see F1 + H2**) |

> Note on sweep 404s: `/accounts/verify-email/sent/` and `/accounts/verify-email/invalid/` are not URL patterns; those templates are rendered directly from `register_view` / `resend_verification_view` / `verify_email_view`. The 10 HTTP 404s in the 225-load sweep came only from direct-path probes of those two non-existent URLs and from `/s/does-not-exist/` (intentional 404 that exposes the broken denial template).

---

## 3. Existing Architecture

- **Stack actually implemented:** Django 5.2 LTS templates + Tailwind Play CDN (`https://cdn.tailwindcss.com`) with an inline `tailwind.config` in `templates/base.html:13-34` (custom `brand` palette, `font-display`, animations). Vanilla JS only. No PostCSS, `tailwind.config.js`, `package.json`, `static/css`, `static/js`, Alpine.js, HTMX, or bundler.
- **Docs vs. code mismatch:** `docs/DECISIONS.md` and `AGENTS.md` specify "Alpine.js (light interactivity) + HTMX where useful"; `requirements.txt` and `README.md` specify vanilla JS + Tailwind Play CDN. **[Static-only]**
- **Base shell (`templates/base.html`):**
  - `<head>` theme script (`:274-345`) applies `.dark` before first paint, resolves `serverTheme` for authenticated users (else `localStorage`, dark default), binds `[data-theme-toggle]` and `#menuBtn` on `DOMContentLoaded`, and POSTs `accounts:theme` with CSRF token when signed in.
  - Global CSS (`:35-272`): native `input`/`select`/`textarea` styling (excluding checkbox/radio/hidden/submit/button/range/color/file), file inputs, checkboxes, placeholders, autofill, `color-scheme`, `.card`, `.btn*`, `.input`, `.form-label`, `.alert*`, `.badge*`, `.avatar`, `.nav-link`, `.table-wrap`, plus a `html:not(.dark)` override block (`:140-272`) for light mode.
  - Authenticated shell (`:349-440`): fixed desktop sidebar + topbar with `{% block page_title %}` / `{% block page_subtitle %}` + `<main>` with Django `messages` and `{% block content %}`.
  - Unauthenticated shell (`:469-530`): marketing hero on `lg` + `{% block unauth_content %}` column + footer.
  - Mobile drawer (`:435-468`): duplicated nav links, theme toggle, sign-out.
- **Inline JS (3 blocks only):** `base.html` (theme + menu), `accounts/login.html:66-82` (`togglePw` password reveal), `accounts/profile.html:122-133` (theme `<select>` sync). No Alpine/HTMX.
- **Forms:** standard Django `{% csrf_token %}` POST forms; field errors rendered manually as `{{ form.field.errors }}` or `.form-hint text-rose-400`; non-field errors via `partials/form_nonfield_errors.html` (hardcoded dark-only Tailwind classes).

---

## 4. Shared Component Inventory

| Component | Defined in | Usage / consistency |
|---|---|---|
| App shell / nav | `base.html:349-468` | Desktop sidebar and mobile drawer duplicated; `{% block page_title %}` topbar vs own `<h1>` duplicated on 16 pages |
| Card | `.card` `base.html` | Widely used; light override present |
| Buttons | `.btn`, `.btn-primary`, `.btn-ghost`, `.btn-danger`, `.btn-sm`, `.btn-xs` (`base.html:91-105`) | 7+ places hand-roll buttons instead; `.btn-brand` used but **undefined** in `lockers/trash.html:42`, `documents/trash.html:39` |
| Inputs / form group | `.input`, `.form-group`, `.form-label`, `.form-hint`, `:where(input…)` | Consistent for Django-rendered widgets in both themes |
| Alerts | `.alert`, `.alert-info/success/warning/error` (`base.html:125-129`) | Django messages use it; hand-rolled dark-only rose alerts in `partials/form_nonfield_errors.html`, `accounts/login.html:21`, `links/public_password.html:11`, `audit/index.html:51-64` |
| Badges | `.badge`, `.badge-outline/brand/success/danger` | Used inconsistently; some inline Tailwind badges |
| Avatar | `.avatar` (`base.html:130`) | Teal gradient background + `#ecfeff` initials; works in both themes (computed `backgroundColor` is transparent because of `linear-gradient` — contrast checker false positive) |
| Empty state | Repeated per template | Present on index pages; no shared partial |
| Table / `.table-wrap` | Per template (8 tables) | Horizontal scroll container prevents page overflow; no `<th scope>` anywhere |
| Confirmation modal / toast / loading state | **Absent** | Required by `docs/UI-GUIDE.md:36-52`; Django messages only |
| Shared partials | Only `partials/form_nonfield_errors.html` | No shared header, table, empty-state, or modal partial |

---

## 5. Responsive Findings

**Evidence:** 225 page loads across 1440×900, 768×1024, 390×844 (dark) and 1440×900, 390×844 (light). `document.scrollWidth - innerWidth = 0` on every load. Screenshots in `/tmp/opencode/audit-shots/`.

1. **[Medium] Tables rely on internal horizontal scrolling on mobile.** At 390px, `.table-wrap` overflow: `/documents/` 543px, `/links/` 469px, `/audit/` 461px, `/temporary-access/` 432px, `/sharing/` 318px; `/dashboard/` and `/contacts/` have no table wrap. Page does not overflow, but users must scroll sideways inside narrow cards with no scroll hint or sticky first column.
2. **[Medium] Hover-only actions are unreachable on touch and keyboard.** `templates/lockers/index.html:46-50` and `templates/lockers/detail.html:35-37` wrap Edit/Delete links in `opacity-0 group-hover:opacity-100`. **[Browser-verified]** On `/lockers/` at both 1440px (after `.focus()`) and 390px, computed wrapper opacity is `0`; links remain `aria-label`-less (`title` only).
3. **[Medium] Small mobile touch targets.** At 390px, 29×29px header theme/menu buttons, 31px-high `.btn-sm` links ("Trash", "New locker", "Upload", "Share document"), 17px-high inline text links ("View audit log", "Manage", "Revoke") — many below the 44×44px recommended target. **[Browser-verified]**
4. **[Low] Duplicated navigation markup** in desktop sidebar and mobile drawer increases the risk of responsive drift; mobile drawer has no Escape-key close or focus trap. **[Browser-verified]** open/close/navigation works via `#menuBtn` and `[data-menu-close]`.
5. **[Low] Auth-page hero is `hidden lg:block`** (`base.html:479`), so tablet/mobile users lose the product value proposition and see only the form column. **[Static-only]**

---

## 6. Dark / Light Theme Findings

**How it works:** Dark is default. Authenticated users follow `user.theme_preference` from the server; anonymous users follow `localStorage`. Toggle updates `localStorage`, `aria-pressed`, icon SVG, and (when signed in) POSTs `accounts:theme`. Light mode uses `html:not(.dark)` overrides rather than Tailwind `dark:` variants; dark is the base stylesheet.

**Verified working:** `theme_toggle_desktop` and `theme_toggle_anonymous` both flip `.dark`, persist across reload, and set `aria-pressed`; `html:not(.dark) body` computed `rgb(246, 248, 251)` vs dark `rgb(11, 17, 24)`; native inputs get white background + dark text in light mode (`0 transparentControls`).

1. **[High] Light mode depends on a hand-maintained CSS whitelist.** `base.html:140-272` enumerates `html:not(.dark)` overrides. Static scan found **12 uncovered color utility tokens**: `hover:text-amber-400` (`contacts/group_detail.html:63`, bright amber on white), `group-hover:text-brand-400`, `group-hover:bg-brand-500/10`, `group-hover:bg-brand-500/20`, `group-hover:bg-indigo-500/20`, `group-hover:bg-purple-500/20`, plus dynamic `{% ... %}` tokens in `audit/index.html` (`bg-brand-500/5{%`, `bg-rose-500/5{%`, `border-brand-500/30{%`, `border-rose-500/30{%`, `text-brand-400{%`, `text-rose-400{%`). Any new Tailwind color utility silently fails or stays dark-colored in light mode. **[Static-only]**
2. **[Medium] Dark-mode low contrast on captions.** `text-slate-500` (`#64748b`) at 11px computes 3.54–3.71:1 on cards/body (147 instances across 17 representative desktop pages) — below WCAG AA 4.5:1. `templates/temporary_access/create.html:47` `text-slate-600` (`#475569`) is **2.33:1** on dark surfaces. `templates/temporary_access/index.html:54` repeats `text-slate-600`. **[Browser-verified]**
3. **[Medium] Light-mode muted copy just under AA.** `html:not(.dark) .muted` (`#64748b`) computes 4.47:1 on white (10 instances); `text-slate-400` in `notifications/index.html` computes 4.34:1. **[Browser-verified]**
4. **[Medium] Undefined `.btn-brand` on Restore buttons** (`lockers/trash.html:42`, `documents/trash.html:39`) → computed `background: rgba(0,0,0,0)`, `border: rgba(0,0,0,0)`, text `rgb(203,213,225)` (dark) / `rgb(51,65,85)` (light): Restore renders as unstyled text in both themes. **[Browser-verified]**
5. **[Low] Hand-rolled dark-only alerts** (`partials/form_nonfield_errors.html:2`, `accounts/login.html:21`, `links/public_password.html:11`, `audit/index.html:51-64`) use `bg-rose-500/10 border-rose-500/20 text-rose-200` without light-mode overrides, diverging from `.alert-error`. **[Static-only]**

---

## 7. Functional Defects

Severity: **Critical** = blocks a core journey; **High** = broken feature / wrong data; **Medium** = degraded interaction or accessibility; **Low** = polish.

### F1 — Critical — Three anonymous templates render into `{% block content %}`, which `base.html` never renders for anonymous users
- **Pages/components:** `templates/accounts/mfa_verify.html:5`, `templates/links/public_document.html:5`, `templates/links/public_denied.html:5`; `templates/base.html:406-407,428` vs `:529`.
- **Exact problem:** The unauthenticated shell renders only `{% block unauth_content %}`. `links/public_password.html` uses the correct block, so password entry works — but after unlocking, the document download page is blank; invalid/expired links show only the marketing hero; and **MFA login verification renders no OTP form**, locking out every MFA-enabled user.
- **Repro steps:**
  1. Sign in as an MFA-enabled user (or set `mfa_pending_user_id` in session) and GET `/accounts/mfa/verify/` → 200 with no OTP input.
  2. GET `/s/<valid_public_link_token>/` → 200 with no document card or Download button.
  3. GET `/s/does-not-exist/` → 404 with only the marketing hero, no "Link unavailable" card.
- **Evidence [Browser-verified]:** `/accounts/mfa/verify/` with a real `mfa_pending_user_id` session → `status 200, forms 0, #id_code 0`; `/s/<token>/` → `status 200, forms 0, downloadLinks 0`; `/s/does-not-exist/` → `status 404, forms 0`.
- **Recommended solution:** Change those three templates to `{% block unauth_content %}` (and verify MFA verify POST end-to-end with a real TOTP code).

### F2 — High — `reason` context variable is never passed to `links/public_denied.html`
- **Page/component:** `templates/links/public_denied.html:4,12`; `apps/links/views.py:78,106,112,121,124`.
- **Exact problem:** Template renders `{{ reason }}` in subtitle and body, but none of the five `render(request, 'links/public_denied.html', status=404/…)` calls provide `reason` (contrast `templates/temporary_access/access_denied.html`, which does). Once F1 is fixed, denial pages will show an empty explanation.
- **Repro steps:** Request any invalid/expired/revoked `/s/<token>/`, inspect context for `reason`. **[Static-only]**
- **Recommended solution:** Pass a specific `reason` (e.g. "Link not found", "Link expired", "Link revoked", "Document unavailable") from every denial branch, matching `apps/documents/views.py`.

### F3 — High — Audit "Verify log integrity" link is malformed
- **Page/component:** `templates/audit/index.html:13`.
- **Exact problem:** `href="{% url 'audit:index' %}?verify=1{{ request.GET.urlencode }}"` omits `&`, so it produces `/audit/?verify=1verify=1` on `/audit/?verify=1` and `/audit/?verify=1q=login` on `/audit/?q=login`; active filters are lost and `verify` is duplicated.
- **Repro steps:** Visit `/audit/?verify=1` or `/audit/?q=login`, read `a[href*="verify=1"]`.
- **Evidence [Browser-verified]:** `audit_ui` → `"verifyLink": "/audit/?verify=1verify=1"`; separate probe on `/audit/?q=login` → `"/audit/?verify=1q=login"`.
- **Recommended solution:** Build the URL in the view with `request.GET.copy()`, set `verify=1`, and use `querystring`; or use `{% if request.GET %}&{% endif %}` with proper escaping.

### F4 — High — Audit "Action" filter is populated from `target_types`
- **Page/component:** `templates/audit/index.html:27-31`; `apps/audit/views.py:36,59`.
- **Exact problem:** The `<select name="action">` options are `Document`, `Locker`, `User`, `Share`, `TemporaryAccess`, `SecureLink` (target types), but the view filters `action__icontains` over action strings such as `auth.login.failed`, `document.view`. Selecting any offered option returns no rows.
- **Repro steps:** Visit `/audit/`, open "Action" dropdown, note options; submit `?action=Document`.
- **Evidence [Browser-verified]:** options array `['All actions', 'Document', 'Locker', 'User', 'Share', 'TemporaryAccess', 'SecureLink']`.
- **Recommended solution:** Pass distinct `action` values from `AuditEvent` to the template for the Action select, and keep `target_types` only for Target type.

### F5 — High — Undefined `is_owner` in `documents/delete.html`
- **Page/component:** `templates/documents/delete.html:16`; `apps/documents/views.py:248`.
- **Exact problem:** Template branches on `{% if is_owner %}` for the Cancel link, but the view passes only `{'doc': doc}`. Owners always fall through to `{% url 'sharing:index' %}` instead of returning to the document detail page.
- **Repro steps:** Load `/documents/1/delete/` and inspect the Cancel href. **[Static-only]** (confirmed from view context; no deletion performed.)
- **Recommended solution:** Add `'is_owner': doc.owner_id == request.user.id` to the view context (or derive from `doc.owner` in template).

### F6 — High — "Locker" column displays the category, duplicating "Category"
- **Pages/components:** `templates/documents/index.html:64,85`, `templates/documents/trash.html:17,36`; `templates/lockers/trash.html:35,39` (duplicate category column).
- **Exact problem:** Header "Locker" renders `doc.locker.get_category_display` instead of `doc.locker.name` (the locker name is in the Name cell), producing identical Locker and Category columns.
- **Repro steps:** Visit `/documents/` and read the Locker and Category columns.
- **Evidence [Browser-verified]:** `/documents/` table shows `Pics` under both Locker and Category.
- **Recommended solution:** Display `doc.locker.name` under Locker; remove the duplicate category column in `lockers/trash.html`.

### F7 — High — Sharing index has no permission-update UI and ignores received-share context
- **Page/component:** `templates/sharing/index.html:16-54`; `apps/sharing/views.py:36-39,104`.
- **Exact problem:** View supplies `given`, `received`, `received_temp`, `permission_choices`, but the template uses only `given`. `sharing:update_permission` has no template entry point, so granted permissions cannot be changed from the UI, and incoming shares are invisible here.
- **Repro steps:** Visit `/sharing/`; no permission selector or received-share section appears.
- **Evidence [Browser-verified]:** main text shows only `DOCUMENT / LOCKER SHARED WITH PERMISSION EXPIRES … Revoke`.
- **Recommended solution:** Add a permission selector/form posting to `sharing:update_permission` on each given share, plus a clear "Shared with me" section for `received`/`received_temp`.

### F8 — High — Temporary Access index renders blank fields for locker-only grants
- **Page/component:** `templates/temporary_access/index.html:22,39-40`; `apps/temporary_access/models.py:20-21`, `forms.py:22-23`, `views.py:17`; contrast `templates/dashboard/index.html:147-150`.
- **Exact problem:** Rows use `g.document.original_name` and `g.document.locker.name`; locker-only grants have `document=None`, so name and locker cells are empty. Dashboard already handles both shapes.
- **Repro steps:** Create a locker-only `TemporaryAccess` grant and visit `/temporary-access/`. **[Static-only]** (test fixture only created document grants.)
- **Recommended solution:** Mirror the dashboard conditional: show `g.locker.name` and "Entire locker" when `g.document` is None.

### F9 — High — `.btn-brand` is undefined on Restore actions
- **Pages/components:** `templates/lockers/trash.html:42`, `templates/documents/trash.html:39`; `templates/base.html:91-105`.
- **Exact problem:** Restore buttons use `btn btn-brand btn-sm`, but `.btn-brand` does not exist, so only `.btn` padding/typography applies — transparent background, no border, no hover state.
- **Evidence [Browser-verified]:** Computed on `/lockers/trash/` in dark: `bg rgba(0,0,0,0)`, `border rgba(0,0,0,0)`, `color rgb(203,213,225)`; light: `color rgb(51,65,85)`.
- **Recommended solution:** Define `.btn-brand` (or replace with `.btn-primary` / `.btn-ghost`).

### Medium functional / UX defects
| # | Page/component | Exact problem & repro | Evidence | Recommended solution |
|---|---|---|---|---|
| M1 | `templates/audit/index.html:18-48` | GET filter form has no submit button; only pressing Enter in Search submits, `<select>` changes do nothing | **[Browser-verified]** `filterSubmit: 0` | Add a visible "Apply filters" `.btn-ghost` submit button (compare `documents/index.html:52`) |
| M2 | `templates/audit/index.html:91` | `<a href="#" title="Metadata">Meta</a>` dead link, no modal or handler — 9 dead links on `/audit/?verify=1` | **[Browser-verified]** `metaLinks: 9` | Implement `<dialog>` metadata panel showing `event.metadata` JSON, or remove link |
| M3 | `templates/accounts/profile.html:20` | "Manage MFA" links to `accounts:mfa_setup`, which redirects back to profile when `mfa_enabled` (`apps/accounts/views.py:394-396`) — enabled users cannot rotate/reset MFA | **[Static-only]** | Point enabled users to a rotation/disable workflow or hide the link |
| M4 | `templates/documents/detail.html:94` | "Create temporary grant" CTA shown to all viewers, but `TemporaryAccessForm` allows only the owner's documents (`apps/temporary_access/forms.py:40`) | **[Static-only]** | Gate CTA with `{% if is_owner %}` |
| M5 | `templates/contacts/group_detail.html:27-31` | Hand-rolled email input ignores `AddMemberForm` passed by `apps/contacts/views.py:95`; no inline validation errors and no `<label for>` / `id` | **[Browser-verified]** `name="email", id="", label:false` | Render `{{ add_member_form.email }}` with `.form-label`, `.input`, and `.errors` |
| M6 | `templates/accounts/profile.html:87` | MFA-disable password input `name="password"` has no `id` and no `<label for>` | **[Static-only]** | Add `id="id_mfa_password"` + `<label for>` |
| M7 | `templates/temporary_access/create.html:47` | `{{ form.one_time }}` rendered without `form.one_time.errors` | **[Static-only]** | Render field errors consistently |
| M8 | `templates/lockers/detail.html:15,24,26` | Mixed manager access: `locker.documents.count`, `{% if locker.documents %}`, `locker.documents.all` | **[Static-only]** | Use one resolved queryset/list consistently |
| M9 | Multiple destructive actions | No confirmation dialog for revoke/remove/mark-all-read/disable-MFA/revoke-session: `sharing/index.html:47`, `temporary_access/index.html:54`, `links/index.html:49`, `contacts/index.html:35`, `contacts/group_detail.html:67-69`, `notifications/index.html:25`, `accounts/profile.html:85-89,99,112` (UI-GUIDE:43 requires confirmation) | **[Static-only]** | Add a shared `<dialog>` confirmation component or dedicated confirm pages |

### Low functional defects
- `templates/lockers/trash.html:35,39`: duplicate category column. **[Static-only]**
- `templates/contacts/index.html`, `templates/sharing/index.html`, `templates/notifications/index.html`, `templates/accounts/profile.html`: inline button markup instead of `.btn` classes. **[Static-only]**
- `favicon.ico` missing → 404 console error on fresh loads (`console_errors` count 1, URL `http://127.0.0.1:8099/favicon.ico`). **[Browser-verified]**

---

## 8. Visual Defects

1. **[Medium] Duplicated page titles on 16 authenticated pages** — `{% block page_title %}` appears in the topbar (`base.html:406`) and the page also renders its own `<h1>` with the same text: `accounts/password_change.html`, `audit/index.html`, `contacts/group_detail.html`, `contacts/index.html`, `dashboard/index.html`, `documents/detail.html`, `documents/index.html`, `documents/trash.html`, `links/index.html`, `lockers/detail.html`, `lockers/index.html`, `lockers/shared_detail.html`, `lockers/trash.html`, `notifications/index.html`, `sharing/index.html`, `temporary_access/index.html`. **[Static-only]** Sweep corroboration: 95/225 loads had 0 `<h1>` (title only in topbar), 25 had 2 `<h1>` (unauth hero + own heading).
2. **[Medium] Unstyled Restore buttons** from `.btn-brand` (see F9). **[Browser-verified]**
3. **[Medium] Dark-only hand-rolled alerts** diverge from `.alert` in light mode (see §6.5). **[Static-only]**
4. **[Low] Inconsistent badge/button/alert styling** — 8+ locations hand-roll components instead of `.btn`/`.alert`/`.badge`; `base.html:385,396,411,445,482` too. **[Static-only]**
5. **[Low] Missing brand/favicon asset** — `static/img/` has only `.gitkeep`; browser requests `/favicon.ico` and gets 404. **[Browser-verified]**

---

## 9. Accessibility Problems

| # | Severity | Problem | Evidence | Recommended solution |
|---|---|---|---|---|
| A1 | Medium | Hover-only action wrappers (`opacity-0 group-hover:opacity-100`) on `/lockers/` and `/lockers/<pk>/` hide Edit/Delete from touch and keyboard focus | **[Browser-verified]** wrapper opacity `0` on `.focus()` and at 390px | Use `opacity-100 sm:opacity-0 sm:group-hover:opacity-100 sm:group-focus-within:opacity-100` or always-visible icon buttons |
| A2 | Medium | Icon-only links in `lockers/index.html:47,50` and `lockers/detail.html:36,37` have `title` but no `aria-label` | **[Browser-verified]** 2 `A` elements with `aria: null` | Add descriptive `aria-label` to every icon-only control |
| A3 | Medium | No authored `:focus-visible` rule for `.btn`, `.nav-link`, `<a>`, `<button>`; CSS defines focus only for inputs (`base.html:78-79,158-164`) | **[Browser-verified]** `focus_visible_nav_link` returned UA default `3px auto rgb(94,234,212)`; `noFocusRuleCount` 4–15 per desktop page | Add global `:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }` |
| A4 | Medium | No `scope="col"` on any `<th>` in 8 tables (`audit`, `documents/index`, `documents/trash`, `links/index`, `lockers/shared_detail`, `lockers/trash`, `sharing/index`, `temporary_access/index`) | **[Static-only]** | Add `scope="col"` (and `scope="row"` for row headers) |
| A5 | Medium | Low-contrast small text: dark `text-slate-500` 3.54–3.71:1 (147 instances), `text-slate-600` 2.33:1 (`temporary_access/create.html:47`); light `.muted` 4.47:1 and `text-slate-400` 4.34:1 | **[Browser-verified]** computed WCAG ratios | Shift dark captions to `#94a3b8` or `#a9b6c8`; light captions to `#475569` |
| A6 | Medium | Small mobile touch targets (29×29 buttons, 17–31px inline links) | **[Browser-verified]** 1–8 offenders per mobile page | Enforce ≥40–44px hit area with padding/min-height |
| A7 | Low | Missing `<label for>` on `contacts/group_detail.html:29` (`email`) and `accounts/profile.html:87` (`password`); `links/public_password.html` error has no `role="alert"` | **[Browser-verified / Static-only]** | Add explicit `<label for>`/`id`; use `role="alert"` for error banners |
| A8 | Low | Mobile drawer has no Escape-key close, focus trap, or focus restore | **[Browser-verified]** `#mobileMenu` toggles `hidden`/`aria-hidden` only | Add Escape handler, focus trap, and return focus to `#menuBtn` |

---

## 10. CSS / JS Technical Debt

1. **[High] Tailwind Play CDN in production.** `base.html:8` loads `https://cdn.tailwindcss.com`; console emits `"cdn.tailwindcss.com should not be used in production…"` on 215/225 loads. No compiled CSS, no local `static/` assets, runtime JIT compilation of arbitrary template classes, and hard dependency on third-party network availability/CSP. **[Browser-verified]**
2. **[High] Light-mode whitelist architecture.** ~130 lines of `html:not(.dark)` selectors in `base.html:140-272` must be updated manually for every new Tailwind utility; 12 color tokens are currently uncovered. **[Static-only]**
3. **[Medium] Inline JS in 3 templates** with duplicated theme-icon SVG strings and duplicated toggle bindings; no external JS module, no progressive-enhancement fallback for disabled JS (theme class applied by script). **[Static-only]**
4. **[Medium] Global low-specificity `:where(input…)` overrides + `!important`** in light mode (`base.html:142-176`) fight Tailwind utility classes and make component-level styling unpredictable; hand-rolled `.btn`/`.alert` CSS duplicates Tailwind utilities. **[Static-only]**
5. **[Medium] No component stylesheets/partials** — 47 page templates repeat nav/hero/table/alert/button markup; only one partial exists. **[Static-only]**
6. **[Low] Documentation drift** — `docs/DECISIONS.md`, `AGENTS.md`, `docs/UI-GUIDE.md` describe Alpine/HTMX, confirmation modal, toast, loading states that do not exist. **[Static-only]**

---

## 11. Top 15 Ranked Issues

| Rank | Severity | Issue | Primary location | First fix |
|---|---|---|---|---|
| 1 | Critical | Anonymous `content` block leaves MFA verification, public document, and denied-link pages blank | `accounts/mfa_verify.html`, `links/public_document.html`, `links/public_denied.html`, `base.html:529` | Switch 3 templates to `{% block unauth_content %}`; verify MFA + public link flows |
| 2 | High | Tailwind Play CDN only; no build step or local CSS | `base.html:8` | Add Tailwind CLI/PostCSS build into `static/css/app.css`, keep `base.html` referencing compiled CSS |
| 3 | High | Audit verify URL malformed (`?verify=1verify=1`, `?verify=1q=login`) | `audit/index.html:13` | Build query string safely with `&` / `request.GET.copy()` |
| 4 | High | Audit Action filter offers target types instead of action names | `audit/index.html:27-31`, `apps/audit/views.py:36` | Pass distinct action values from `AuditEvent` |
| 5 | High | `reason` undefined on `public_denied.html` | `links/public_denied.html`, `apps/links/views.py` | Pass explicit denial reason from all branches |
| 6 | High | Undefined `is_owner` in document delete → wrong Cancel target | `documents/delete.html:16`, `apps/documents/views.py:248` | Pass `is_owner` in context |
| 7 | High | "Locker" column shows category (duplicate Category) | `documents/index.html:64,85`, `documents/trash.html:17,36` | Show `doc.locker.name` under Locker |
| 8 | High | Sharing index lacks permission-update UI and received shares | `sharing/index.html`, `apps/sharing/views.py` | Wire `sharing:update_permission` and render `received`/`received_temp` |
| 9 | High | Temporary Access index blanks locker-only grants | `temporary_access/index.html:22,39-40` | Mirror dashboard's locker/document conditional |
| 10 | High | `.btn-brand` undefined → unstyled Restore buttons in both themes | `lockers/trash.html:42`, `documents/trash.html:39` | Define `.btn-brand` or use `.btn-primary` |
| 11 | Medium | Hover-only actions + missing `aria-label` on icon-only links | `lockers/index.html:46-50`, `lockers/detail.html:35-37` | Always visible on touch/focus; add `aria-label` |
| 12 | Medium | Light-mode whitelist misses 12 color utilities; dark captions below AA | `base.html:140-272`, 17 templates | Replace whitelist with design tokens + semantic text classes |
| 13 | Medium | Duplicated page titles (topbar + `<h1>`) on 16 pages; duplicated nav markup | `base.html:406,361-375,449-460` + 16 templates | Single page heading in content or topbar; extract nav partial |
| 14 | Medium | No confirmation modal, toast, loading state; audit dead "Meta" links and no filter submit button | `audit/index.html:18-48,91`, `base.html` | Add shared `<dialog>`/toast components and filter submit |
| 15 | Medium | Accessibility baseline: no authored `:focus-visible`, no `scope` on table headers, small mobile hit targets, 2 missing labels | 8 tables, `base.html`, `contacts/group_detail.html`, `accounts/profile.html` | Global focus ring, `scope="col"`, ≥44px targets, explicit labels |

---

## 12. Recommended Stabilization Sequence (before redesign)

1. **Fix Critical anonymous block mismatch** (#1) and add browser regression tests for MFA verification GET/POST, public link unlock→download, and public link denial reason.
2. **Compile Tailwind locally** (#2): add Tailwind CLI/PostCSS config, generate `static/css/app.css`, remove Play CDN; add `favicon` asset to stop 404.
3. **Fix data/context defects** (#3–#10) in one small commit series: audit verify URL + action options + filter submit + dead Meta link; `reason`; `is_owner`; document/locker table columns; sharing permission UI; temporary access locker grants; `.btn-brand`.
4. **Accessibility and interaction baseline** (#11, #14, #15): focus-visible tokens, `aria-label`s, always-visible touch actions, `scope="col"`, labels, confirmation `<dialog>`, toast and loading states, mobile drawer Escape/focus trap.
5. **Deduplicate shell and standardize components** (#13): extract nav/page-header/empty-state/table/alert/button partials; remove duplicate `<h1>` titles; replace hand-rolled alerts/buttons with shared classes.
6. **Theme token cleanup** (#12): replace the `html:not(.dark)` whitelist with CSS custom properties (`--bg`, `--surface`, `--text`, `--muted`, `--border`, `--accent`) and semantic classes so dark/light parity is automatic; fix low-contrast captions.
7. **Update docs** (`docs/DECISIONS.md`, `AGENTS.md`, `docs/UI-GUIDE.md`) to match the actual stack.

**Verification gate:** `.venv/bin/pytest -q`, `manage.py check`, `makemigrations --check --dry-run`, and re-run the 225-load Chromium sweep with zero Critical/High defects, zero console errors/warnings, and zero WCAG AA failures on body/caption text.

---

## 13. Recommended Redesign Sequence (after stabilization)

1. **Define the design system first** — tokens, type scale, spacing grid, elevation, semantic colors, component specs in both themes (no page-by-page one-offs).
2. **Rebuild shared shell** — single navigation source, unified topbar/page-header, breadcrumbs, command-style quick actions, toast host, modal host.
3. **Redesign high-value screens in order:** Dashboard (trust/activity overview) → Lockers & Documents (vault hierarchy, file table/cards) → Sharing & Temporary Access & Links (permission matrix, expiry, revocation) → Audit & Profile/Security (MFA, sessions, theme).
4. **Convert tables to responsive card/row patterns** on mobile instead of horizontal scroll containers.
5. **Polish motion and states** — 150–200ms transitions, skeleton loading, optimistic confirmations, empty/error/permission-denied states with clear recovery CTAs.
6. **Full dark/light parity QA** across all 47 templates at 1440/768/390px.

---

## 14. Premium Fintech + Digital Vault Design Direction

**Positioning:** Treat DigiLocker as a *private vault*, not a generic file manager. Every screen should communicate custody, cryptographic integrity, and precise control — the visual language of a modern fintech ledger (Stripe/Linear/Mercury restraint) fused with a bank-grade safe deposit UI.

- **Palette:** Deep obsidian/slate canvas (`#080d14`), raised charcoal surfaces (`#101823` / `#141e2b`), hairline borders (`rgba(148,163,184,0.12)`), one restrained teal accent (`#14b8a6` → `#2dd4bf`) reserved for primary actions and verified states; amber for expiring access, rose for destructive/revocation, emerald for integrity-verified. Light theme: cool porcelain canvas (`#f6f8fb`), pure white surfaces, slate-900 text, same teal accent darkened (`#0f766e`) for AA contrast.
- **Typography:** Clean geometric sans (`Inter` / `Plus Jakarta Sans` via self-hosted font), `font-display` for numeric/identifier emphasis, tabular numerals for sizes, dates, and audit timestamps; tight tracking on headings; uppercase 10–11px micro-labels for metadata.
- **Vault metaphors (tasteful, not gimmicky):** Locker cards as "compartments" with category/owner/item counts, a clear encryption/integrity badge (`SHA-256 · AES/Fernet · Verified`), chain-of-custody timeline in Audit, permission "tickets" with expiry countdown and one-use indicators for Temporary Access and Secure Links.
- **Layout:** Desktop sidebar (240px) + 68px topbar + max-width 1320px content; generous 24–32px card padding; a single primary CTA per screen; metadata in quiet secondary type (`#94a3b8` dark / `#475569` light) to pass AA.
- **Component system:** Token-based `.btn` (primary/secondary/ghost/danger), `.card` (elevated + inset variants), `.badge` (brand/success/warning/danger), `.input` (default/focus/error), `.alert` (info/success/warning/error with `role="alert"`), `.table` (responsive row cards on mobile), `.empty-state` (icon + headline + one CTA), `.modal` (`<dialog>` with Escape + focus trap), `.toast` (`aria-live="polite"`), `.skeleton` (`aria-busy`).
- **Motion:** Subtle 150–200ms ease-out, no decorative parallax; respect `prefers-reduced-motion`.
- **Keep unchanged:** Django template architecture, server-side auth/authorization and audit logic, existing URL structure, dark-default + per-user theme persistence, and all committed README credits.

---

## Appendix — Evidence & Limitations

- **Sweep:** `/tmp/opencode/sweep.js` → `/tmp/opencode/audit-sweep.json` (225 loads: 35 auth + 10 anon URLs × 5 viewport/theme combos; 215 HTTP 200, 10 intentional/non-route 404s; 0 document-level horizontal overflows; 0 transparent form controls; 0 unlabeled `id`-bearing controls; 215 Tailwind CDN warnings, 11 favicon 404 errors).
- **Accessibility/contrast:** `/tmp/opencode/a11y.js` → `/tmp/opencode/audit-a11y.json` (42 desktop dark/light + mobile audits across 17 representative pages). Avatar `.avatar` uses a `linear-gradient`, so its transparent computed `backgroundColor` produces a false 1.04:1 result — excluded from reported contrast defects.
- **Interactions:** `/tmp/opencode/interactions.js` → `/tmp/opencode/audit-interactions.json` (theme toggle, mobile menu, password reveal, login/register errors, audit UI, document search, focus ring, console errors).
- **Screenshots:** `/tmp/opencode/audit-shots/` (57 PNGs across desktop/tablet/mobile and dark/light).
- **Static scan:** template/context/CSS utility audit across all 49 templates and relevant views (see §7–§10 for **[Static-only]** tags).
- **Limitations:** Phase 1 was strictly read-only on the application. Destructive flows (delete/purge/revoke), real file uploads, real TOTP submission, and email verification delivery were **not** executed; defects in those paths are reported only where confirmed statically. Local DB fixtures (group, friend, share, temporary grant, public links, trashed document/locker, MFA-pending session) were created solely to render detail pages and are not committed.
