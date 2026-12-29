# Project Status (single source of truth)

Legend: `[ ]` not started · `[~]` in progress · `[x]` completed and verified ·
`[!]` failed / needs attention · `[B]` blocked

## Backend (Django 6.1 + DRF; SQLite dev / Postgres prod, 16 apps)

- [x] Foundation (accounts roles, token auth + customer OTP, me) — tests verified
- [x] Customer & Vehicle (search, mileage ledger, lower-km rejection, customer isolation A-vs-B) — tests verified
- [x] Customer & Vehicle (search, mileage ledger, lower-km rejection) — tests verified
- [x] Reception (30s flow, auto mileage, 8-step status machine) — tests verified
- [x] Inspection & Finding (categories, severity, suggested repair) — tests verified
- [x] Repair Order (7-step machine, vehicle-match check) — tests verified
- [x] Diagnostics (OBD device, session, ECU, DTC, vehicle history + repeat highlight) — tests verified
- [x] Inventory (ledger, negative-block + audited override, PO receive, price history) — tests verified
- [x] Finance (snapshot invoice, finalize/cancel lock, multi-payment, idempotency key, expenses, summary) — tests verified
- [x] Customer Panel backend (estimate, audited approval, warranty + coverage check, passport, delivery) — tests verified
- [x] Engagement (loyalty earn/redeem guard, referral anti-abuse + qualify-once, segments, campaign funnel) — tests verified
- [x] Automation (notifications + prefs, service-due generator idempotent, rules + cooldown runner, execution log) — tests verified
- [x] Integrations (provider abstraction + console backend + retry log, payment intent + idempotent confirm) — tests verified
- [x] AI assistant (rule-based guidance, safety engine, mechanic summary, no definitive diagnosis) — tests verified
- [x] Appointments (overlap guard, accept/reject, customer owns own) — tests verified
- [x] Reports overview (revenue, repairs by status, customers, debtors, stock) — tests verified
- [x] Multi-shop readiness (Shop model, Customer.shop nullable, User.shops M2M) — tests verified

## Frontend (static, RTL-first)

- [x] Landing (`landing/`) — structure verified by code review, booking wired (staff-mode live, anon local)
- [x] Frontend React (`frontend/`, RTL-first, Vite): Landing (component structure, tamir content), Dashboard (oil-style sections, tamir APIs), Login (staff + OTP tabs), MyPanel (`/my`: profile/vehicles/passport/approvals/self-booking), full admin sidebar (11 groups, 43 routes, ~28 real pages, role gating), PWA draft (manifest + SW + offline) — build verified
- [x] Owner dashboard demo (`dashboard/`) — structure verified by code review
- [x] Workshop board demo (`board/`) — structure verified by code review
- [x] Admin registration (15 apps in `/admin/`) — `manage.py check` OK, 50 models in index
- [x] Wire board/dashboard/landing-booking to real API — board + dashboard live, landing staff-mode live (public self-booking waits on OTP auth)
- [ ] Manual browser verification (desktop + mobile + RTL) — not verified

## Tests

- [x] Backend suite: 162 passed, 0 failed (full suite, executed 2026-10-22)
- [x] Production deployment setup: env loading, Postgres support, gunicorn +
  WhiteNoise + nginx/systemd configs, media/static serving, backups
  (see `docs/DEPLOYMENT.md`)

## Last Session

Completed:

- All 11 backend phases + appointments/reports/multishop + docs system
- Board wired to live API (token login, live/demo modes, quick-create)
- Dashboard wired to live API (token login, live/demo modes, KPI mapping)
- Landing booking wired staff-mode (live POST with token + customer id, honest fallback) + admin registration (50 models) + customer OTP (8 tests) + prod hardening (env settings + backup script) + vehicle isolation fix (5 tests) + React panel/PWA + master audit (P0/P1 fixes, trade-lists, photos, QR, audit-log, throttles — see `docs/AUDIT.md`) + admin sidebar completion (43 routes, role gating — see `docs/ADMIN_SIDEBAR_COMPLETION_REPORT.md`)

Tests:

- 162/162 backend tests passing (executed 2026-10-22, not estimated)

Known issues:

- Static frontends still use demo JSON (clearly labeled); no fake production data anywhere
- Manual browser verification not performed (no browser automation available)

Next recommended tasks:

- Real SMS/Telegram/Bale providers (OTP + notifications currently console channel; abstraction + retry log ready)

Blocked:

- Nothing
