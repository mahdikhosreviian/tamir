# TODO

## Open

- [x] Wire `board/` kanban to real APIs (login + live/demo, list/move/deliver/quick-create — verified live, JS syntax OK)
- [x] Wire `dashboard/` KPIs to real APIs (login + live/demo, finance summary + workshop/invoice/stock mapping — 7 endpoints 200, JS syntax OK)
- [x] Wire `landing/` booking form to appointments API (staff-mode live POST when token + customer id present, service-label→code map, overlap/401 honest messages, anon keeps local request + spam guard — verified live 201/400/401, JS syntax OK)
- [x] Customer panel UI (`frontend/` Login OTP tab + `/my` MyPanel: profile/vehicles/passport/history/estimates-approve/self-booking + trade-lists/notifications — verified build, isolation kept)
- [x] UI/UX completion (uiuxprompet: role-aware dashboard, Escape drawer, bottom-nav, 403 banner, 44px touch, real server-search, findings severity filter, modal qualify/retry, landing 17 sections + sticky bar + JSON-LD — `check:nav` NAV-OK + `build` OK + 25 backend tests OK)
- [x] Customer self-register for online booking (OTP verify `name?` + redesigned Login `?register=1&next=/my` + landing CTA — accounts 17/17 + build OK)
- [x] Customer register with password, no SMS (POST `auth/register` new-numbers-only anti-takeover + POST `auth/password` + 3-tab Login + MyPanel set-password — accounts 25/25 + build OK)
- [x] Customer add-vehicle (`POST /vehicles/` own-only + form dar `/my`) + appointment visibility fix (status filter real + customer column + upcoming dashboard — appointments+vehicles 18/18 + build OK)
- [x] Appointment approve dar list + notify customer (pending panel ba tayed/rad + auto-notification bedone dupe — appointments 6/6 + build OK)
- [x] Real SMS/Telegram/Bale providers behind `integrations` abstraction (real send + honest status, no fake) + midnight digest (admin notif + 3-channel 00:00, idempotent) — automation+integrations 18/18 + build OK
- [x] Bot auto-link mobile→chat_id (webhook + setWebhook UI + link badges — integrations+customers 20/20 + build OK)
- [x] Upcoming fix:-data 1405→Miladi + date validation + Tehran/Jalali UI (appointments 7/7 + live smoke + build OK)
- [x] Customer+vehicle one-place (quick form dar `/customers` + add-vehicle dar detail — build OK, no backend change needed)
- [x] No-code selects (ModelSelect + relOptions dar 12 form + 2 detail — live 9 endpoint 200 + build OK)
- [x] Linked customer↔vehicle (moshteri→faghat mashin khodash؛ mashin→lock malek — build OK)
- [x] Workshop one page (reception+inspection tabs + redirect — NAV-OK 44/34 + build OK)
- [x] Estimates tab — ojrat/gheymat dar workshop (3rd tab + apprentice strip — panel 11/11 + build OK)
- [x] WorkshopSheet modal (car+reception+finding+labor one place — panel 12/12 + build OK)
- [x] Sheet-only creation (hazf add joda + redirect — NAV-OK 43/34 + build OK)
- [x] Findings UI removed (tab+sheet — backend kept — build OK)
- [x] LoginLanding premium + modal/button system (dark theme + Reveal + 2-col login + ConfirmDialog — NAV-OK + build OK, no browser test)
- [x] Delivery car-based + send (vehicle search + staff send endpoint — panel 14/14 + build OK)
- [x] Delivery misses nothing (other_invoices + reception invoice section — panel 15/15 + build OK)
- [x] WorkshopSheet: پذیرش-e ساده (km+مشکل+اجرت ekhtiari) + baravord/khatt-e ejrat khodkar braye malek (NAV-OK + build OK, no browser test)
- [ ] Manual browser verification: desktop + mobile + RTL + no-overflow (once)
- [x] PWA/offline draft (`manifest.webmanifest` + `sw.js` static-cache + `offline.html`, API network-only, no stale fake data — in `dist/`)
- [x] Customer OTP auth (6-digit hashed, 5-min expiry, 5-attempt lock, 3/hour rate limit, staff-phone 403 — 8 tests OK; delivery via configured provider, console until then)
- [x] Real SMS/Telegram/Bale providers behind `integrations` abstraction (done — see top entry; per-provider `admin_to` + midnight digest)
- [ ] Real payment gateway behind PaymentIntent (confirm flow already idempotent)
- [x] Register models in Django admin (15 apps, 50 models in admin index — `manage.py check` OK)
- [x] Production settings split (env SECRET_KEY/DEBUG/ALLOWED_HOSTS/CORS + secure flags, dev defaults unchanged — verified both modes)
- [x] Backup/restore procedure (`backend/backup.py` + retention + round-trip verified, `backups/` gitignored)
- [x] PWA/offline draft (idempotency keys already in place for payments; SW bounded, offline honest)
- [x] Security hardening pass (masterprompet audit: P0 IDOR/finance fixes + P1 guards — see `docs/AUDIT.md`)
- [x] Trade-price versioned lists (`trade-lists`/`trade-items`)
- [x] Reception photos + upload validation + MEDIA dev serving
- [x] Real entry QR (`panel/qr/`) + React QR section
- [x] AuditLog (owner API + hooks) + throttles + prod fail-fast + `requirements.txt` + `run_automation` command
- [x] React landing booking + AI box in panel + frontend error/empty/retry hardening
- [x] Admin sidebar completion (11 groups, 43 routes, ~28 real pages, CrudPage infra, role gating, check:nav + build + 112 tests + live smoke — see `docs/ADMIN_SIDEBAR_COMPLETION_REPORT.md`)
- [x] Missing APIs for menu (auth/shops, auth/users, inventory/transactions, inventory/price-history + tests)

## Bugs

- [ ] None open (112/112 tests passing)

## Bugs

- [ ] None open (72/72 tests passing)

## BUG-001 — (template, no open bugs)

Status: N/A
