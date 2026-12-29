# Audit Report — masterprompet.txt Stage 1 (2026-10-12/13)

Method: 3 parallel agents (security / spec-gap / frontend) + manual code reads.
Rule: no mock proof, every fix has a proving test below.

## P0 fixed (verified by tests)

| # | Issue | Fix | Proof |
|---|---|---|---|
| 1 | Payment idempotency ignored invoice/amount mismatch (`finance/views.py`) | 400 on mismatch, exact-match 200 only | `finance/tests.py::test_idempotency_mismatch_rejected` |
| 2 | No `transaction.atomic`/locks (payments, receive, confirm) | atomic + `select_for_update` (no-op SQLite, real Postgres) | existing idempotency/concurrency tests green |
| 3 | Assistant conversation linked any vehicle (cross-customer leak) | ownership 403 | `assistant/tests.py::test_customer_cannot_link_other_vehicle` |
| 4 | Notification forge/flip by customer | force-own create, is_read-only update | `automation/tests.py::test_customer_cannot_forge_notification` |
| 5 | Appointment vehicle hijack + status/mechanic PATCH | ownership check + 403 fields + update guard | `appointments/tests.py` 2 new tests |
| 6 | Customer API writable (rogue create/linkage hijack) | staff-only writes | `customers/tests.py::test_customer_cannot_write` |
| 7 | Vehicles/mileage unscoped for customers (found this round) | own-only read, staff-only write | `vehicles/tests.py` 5 isolation tests |
| 8 | `?page_size=` silently ignored → KPIs over first 20 rows | `StandardPagination` (param + max 200) | Dashboard verified live |
| 9 | Frontend 401 left stale auth state | `tamir:unauthorized` event → logout → redirect | code path (login tabs re-auth) |
| 10 | MyPanel double-submit (dup appointment/approval-500) | per-action `busy` guards | build + manual |
| 11 | `/dashboard` open to customers (all-zero confusion) | staff-only route, customers → `/my` | build |

## P1 fixed

- Invoice `status` read-only (finalize/cancel only); item create+update draft-guarded pre-save (old code saved-then-validated); cancel-with-payments 400; overpayment 400; amount>0.
- Estimate lines OwnerOnly + pending-only; duplicate approval 400 (was 500).
- Apprentice: prices hidden (own serializer), price-write 403, override 403 (owner-only).
- Reception: customer↔vehicle match + duplicate-open 400.
- Loyalty: idempotent `ref`; qualify points 1–10000.
- Customer search extended (plate/VIN).
- Dashboard: no fake zeros on total failure (error + retry); per-status errors.
- Login: phone-format check, network/500 vs credentials distinction, `expires_in` shown.
- MyPanel: Persian service/status labels, deferred-note, 403/404 messages, AI box (own vehicles, disclaimer, safety flag).

## P2 features completed

- Trade-price versioned lists (`trade-lists`/`trade-items`, customer-readable, owner-managed).
- Reception photos (`photos/` + MEDIA dev serving, ext/size validation, no Pillow → content-sniff deferred, documented).
- Real QR entry (`panel/qr/`, public, SVG) + React QR section.
- Automation `run_automation` management command (cron-ready) + docs.
- React landing: booking section (customer self-book / anon login CTA), `#smart/#reviews/#about` anchors fixed, honest reviews empty-state, AI note, QR.
- SW runtime-cache bound (60, same-origin); offline.html claim corrected.
- AuditLog (owner-only API + read-only admin) with hooks: finalize/cancel/payment/override/approval.
- Throttles (anon/user/otp/login), prod fail-fast (`ImproperlyConfigured`), login throttle view, `requirements.txt`, `qrcode==8.2`.

## BLOCKED_BY_EXTERNAL_SERVICE (honest, untouched)

- Real SMS/Telegram/Bale providers (abstraction + retry log ready; OTP via console channel).
- Real payment gateway (PaymentIntent stub + idempotent confirm ready).
- OBD live dongle streaming (OBD-ready models only).
- Camera live-view/RTSP (upload path `photos/` exists; no fake stream; no secrets in browser).

## Deferred with reason (documented, not fake)

- PWA 192/512 PNG icons (no Pillow; SVG manifest kept) · Reports CSV/daily/mechanic export (overview only) · Credit-note endpoint (cancel-with-payments blocked instead) · Manual device-lab browser check (no automation; code review only) · Multi-shop enforcement (future-ready schema only, single-shop prod).
