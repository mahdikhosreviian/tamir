# API (`/api/v1/`, token auth)

Auth: `POST auth/token/` (username/password, throttled — staff + customer with password) · `GET auth/me/` ·
`POST auth/register/` {phone, password, name} → {token} 201 (customer self-register, new numbers only; staff/existing → 400; role always customer) ·
`POST auth/password/` (auth — set own password, e.g. OTP customer) ·
`POST auth/otp/request/` {phone} → code via SMS channel (console in dev) ·
`POST auth/otp/verify/` {phone, code, name?} → {token} + customer link (self-register;
name ۲–۶۰ حرف فقط برای ساخت/تکمیل نام پیش‌فرض، نام واقعی بازنویسی نمی‌شود) ·
`GET auth/audit/` (owner-only audit trail) ·
`auth/shops/` + `auth/users/` (owner-only shop settings & roles)

- `health/` — public liveness
- `customers/` — CRUD + `?search=` (name/mobile)
- `vehicles/` (`?customer=`, `?search=` brand/model/plate/vin — customer can POST own vehicle; customer/status forced server-side) · `mileage/` (POST validated, staff-only) · `vehicles/:id/history/`
- `receptions/` (`?status=` `?vehicle=`) · status read-only after creation ·
  `receptions/active/` (`?search=` name/mobile/plate/problem/number, `?status=` CSV,
  `?ordering=` updated_at/created_at/priority) — active work queue, excludes delivered ·
  `receptions/:id/status/` (POST status/reason/part_name/part_eta — validated transitions) ·
  `receptions/:id/deliver/` (POST, owner only, requires ready + passed test) ·
  `receptions/:id/casefile/` (unified case: repair, events, operations, photos, parts,
  estimate; invoices/prices owner only) · `receptions/photos/` (upload, ext/size validated)
- `inspections/`, `items/` (`?inspection=`), `findings/`
- `repair-orders/` (`?status=` `?reception=`; status/test fields read-only) ·
  `repair-orders/:id/test/` (POST passed/result/notes — only in reception `testing`) ·
  `repair-orders/:id/operations/` (GET/POST kind=diagnosis|work|note, text)
- `diag/devices|sessions|ecus|dtcs/` (`?vehicle=` `?code=`)
- `inventory/categories|parts` (`?low=1`) `|suppliers|orders` (+`receive/`)
  `|order-items|consume/` (POST part/qty/reason/override) ·
  `inventory/trade-lists|trade-items/` (versioned trade prices) ·
  `inventory/transactions|price-history/` (read-only; transactions `?ref=` e.g.
  `RO-000001`, `?part=`, `?kind=`)
- `finance/summary/` · `finance/invoices/` (`?reception=` `?vehicle=` `?status=`) (+`finalize/`, `cancel/`) ·
  `finance/items|payments|expenses/` (payments: idempotent `key`, mismatch → 400)
- `panel/estimates|estimate-lines|approvals|warranties` (+`check/`) ·
  `panel/my-cases/` (customer only — own open receptions + live status/waiting, no prices) ·
  `panel/passport/?vehicle=` · `panel/delivery/?reception=` (owner; status/test_passed/can_deliver) ·
  `panel/delivery/send/` (POST owner; manual resend — delivery itself auto-creates the
  customer notification with repairs + invoice items/totals) · `panel/qr/` (public entry QR)
- `engage/levels|accounts|transactions|codes|events` (+`qualify/`) ·
  `engage/segments` (+`evaluate/`) · `engage/campaigns` (+`build-audience/`, `funnel/`) ·
  `engage/recipients/`
- `auto/notifications|prefs|reminders` (+`generate-service/`, notifications `?kind=`) ·
  `auto/rules` (+`run/`) · `auto/executions/` (`?failed=1`) ·
  `auto/digest/send/` (POST owner — midnight digest: admin notif + sms/telegram/bale, 1/day)
- `integrate/providers|logs` (+`send/`, real `retry/`, +`providers/:id/webhook/` setWebhook; provider `config` write-only + `configured`/`webhook_url` flags; real telegram/bale/sms send, honest status, tokens never logged)
- `integrate/bots/:kind/:secret/webhook/` (public — bot update receiver; links chat_id to customer by mobile, auto)
- `ai/` (conversations) +`ask/` +`summary/` +`disclaimer/`
- `appointments/` (`?status=`, +`accept/`, `reject/`; list shows `customer_name`/`customer_mobile` so staff sees who booked; accept/reject auto-creates `appointment` notification for customer, no dupes)
- `reports/overview/`

Lists paginate (20 default, `?page_size=` up to 200).

Errors: 400 with Persian `detail` for business-rule violations;
401 unauthenticated; 403 forbidden (staff-only vs owner-only vs own-data).
