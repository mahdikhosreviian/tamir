# Architecture

Modular monolith (spec rule 16). No microservices, no Redis, no Docker yet (rule: no overengineering).

## Backend (`backend/`, Django 6.1 + DRF, SQLite)

Apps: accounts, customers, vehicles, receptions, inspections, repairs,
diagnostics, inventory, finance, panel, engagement, automation,
integrations, assistant, appointments, reports.

- Auth: DRF Token + session. `AUTH_USER_MODEL = accounts.User`.
- Timezone: Asia/Tehran, `USE_TZ=True`.
- API base: `/api/v1/`, paginated (20), `IsAuthenticated` default.
- Business logic lives in models (`clean`/`save`/helpers); frontend never the source of truth (rule 3).
- Status machines enforced in `clean`/`save` AND re-checked in views (adjacent-only).
- Money: snapshot prices on invoice/estimate lines (rule 7).
- Inventory: transaction ledger only, never a bare counter (rule 8).
- Idempotency: payment `key` unique + get-or-create (rule 10).

## Frontend (static, no framework)

`landing/`, `dashboard/`, `board/` — plain HTML/CSS/JS + JSON demo files
(clearly labeled demo). Designed to be replaced by real API calls (TODO).

## Data flow

Reception → MileageEvent + vehicle in_shop → Inspection → Finding →
Estimate → Approval (audited) → RepairOrder → Invoice (snapshot) →
Payment (idempotent) → Delivery → Warranty → Reminder → Loyalty/Referral.
