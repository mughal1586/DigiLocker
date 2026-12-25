# UI Guide — Modern Web App UI

## Goal
A modern, professional web application UI (desktop-first, responsive). No mobile-app framing for now.

## Theme
- **Dark mode is default.**
- Light mode is available via a visible toggle.
- Persist theme preference (localStorage and/or user setting).
- Both themes must be fully styled (backgrounds, text, borders, inputs, tables, modals, alerts).

## Layout
- **Desktop (primary):** sidebar navigation + top bar + main content area.
- **Smaller screens:** sidebar collapses to a menu/drawer; content stacks cleanly.
- Max content width constrained; cards/tables use comfortable spacing.

## Navigation (end-user)
- Dashboard
- Lockers / Documents
- Shared / Links
- Notifications
- Profile / Settings

Admin/security views can be separate but styled consistently.

## Visual system
- Typography: clean sans (e.g. Inter/system-ui).
- Dark palette (default): deep slate background, elevated surfaces, soft borders, high-contrast text.
- Light palette: light neutral background, white surfaces, clear borders.
- Accent: one strong primary (teal/indigo/blue) + semantic danger/success/warning.
- Surfaces: rounded-xl/2xl cards, subtle borders/shadow.
- Spacing: generous (no cramped forms).
- Icons: consistent line icons (Lucide/Heroicons SVG).
- Motion: subtle transitions only (150-200ms).

## Components to reuse
- App shell (`base.html`)
- Sidebar + top bar
- Theme toggle (dark/light)
- Card, button (primary/secondary/danger), badge, alert/toast
- Form field with label/help/error
- Empty state block
- Confirmation modal for destructive actions
- File/document list item
- Audit/log row

## Screen states (required)
- Loading
- Empty ("No lockers yet" + CTA)
- Error (inline, human-readable)
- Success confirmation
- Permission denied / expired link / not found

## Accessibility / quality
- Proper labels and `for` attributes
- Visible focus rings
- Color contrast OK in both dark and light modes
- Keyboard-friendly forms and navigation
- No horizontal overflow on common screen sizes
