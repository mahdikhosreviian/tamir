# Changelog

## 2026-10-19 — WorkshopSheet: پذیرش-e ساده + اجرت yekja

### Changed

- Bug: age mashin faghat paziresh-e «تحویل شده» dasht, sheet ono be onvan-e
  baz neshoon midad va form-e «پذیرش جدید» nemiad → alan faghat paziresh-e
  baz (`status != delivered`) neshoon dade mishe.
- Paziresh-e sade (yek form, bedoone toggle/dokme-e ezafi): km (pish-por az
  `current_km`) + مشکل/شرح کار + «اجرت (تومان) — اختیاری» (faghat malek).
  «نوع مراجعه/اولویت» zir-e «جزئیات بیشتر» (pishfarz baste).
- Ba yek «ثبت پذیرش»: paziresh + (agar ejrat vared shode) baravord +
  khatt-e ejrat khodkar sabt mishavad؛ malek dige click-e «+ ساخت برآورد»
  nemizane. Baraye paziresh-haye ghadimi button hanuz hast.
- Section 3 faghat baraye malek va vaghti paziresh-e baz vojud dare
  («قطعات و خدمات بیشتر»).
- `STATUS_FA` be do map joda shod: `REC_STATUS_FA` (label-e dorost-e
  status-e paziresh — ghablan az map-e baravord miyoomad) + `EST_STATUS_FA`.

### Verified

- `check:nav` NAV-OK (43/34/45)؛ `build` OK.
- NO browser test (browser tool nadarim) — flow faghat ba code review.

## 2026-10-18 — Landing2: cinematic hero + mockup-4 restyle

### Changed

- Hero → full-bleed cinema-i (aks 1.jpg background + overlay + watermark):
  matn-e RTL + eyebrow «سرویس باکیفیت، قیمت شفاف» + 3 badge icon-dar
  (فاکتور شفاف / پرونده دیجیتال / ضمانت) — float card-haye ghadimi hazf
  (aks digar koochak/card-i nist; hero noghte-e ghoflat-e safhe ast).
- Navbar: brand-mark (Wrench) + hover-underline-e amber + mobile menu ba
  icon-e Menu/X (hame link-ha real — hich link-e mordeh).
- Services: card-ha icon-dar-e bozorgtar + «رزرو این خدمت» ba chevron؛
  strip 4-item ba icon (Timer/Car/Shield/Bell).
- Trust: icon-haye amber ezafe shod (FileText/ClipboardCheck/Search/Shield/Message).
- Process: shomare-ha dayere-i amber (7 ghadam-e vaghei haman).
- About: split-e 2-sotune ba aks 2.jpg + CTA؛ Passport: yek khatte
  «گزارش قبل و بعد dar parvan deh» (ghabeliat-e vaghei-e receptions).
- Footer: 4-sotune-e herfe-i (brand / dastresi / hesab / tamae) + bottom bar
  ba © + link-ha؛ ettelaat-e tamass honeuz az settings-e malek (fake na).
- Login: brand-mark dar auth-visual (logic/auth/API hich taghir nakard).
- CSS: hazf-e float-card/hero-visual/car-card/hodud 200 khatt-e murde.

### Verified

- `check:nav` NAV-OK (43/34/45)؛ `build` OK (CSS 25.0KB / Landing 26.4KB).
- NO browser test (browser tool nadarim) — responsive/render faghat ba
  code/CSS review; test-e vizual edea nemikonam.

## 2026-10-18 — Ordering fix: 18 model + migration drift

### Changed

- 18 model ke dar endpoint-haye paginated bedoone `Meta.ordering` boodan
  (`UnorderedObjectListWarning` — natije-ye pagination nasaz momkene bood)
  `ordering = ["id"]` gereftan: `Shop`, `Approval`, `InspectionItem`,
  `OBDDevice`, `ECU`, `PartCategory`, `Supplier`, `PurchaseItem`,
  `InvoiceItem`, `LoyaltyAccount`, `ReferralCode`, `ReferralEvent`,
  `Segment`, `Campaign`, `CampaignRecipient`, `NotificationPreference`,
  `AutomationRule`, `EstimateLine`. Hich API/route/logic taghir nakard.
- Migration drift-e ghadimi (`Notification.kind` choices jolo-tar az
  migration bood) ba `makemigrations` sync shod.
- 8 migration-e jadid sakhte va apply shod.

### Verified

- Backend: 147/147 test PASS (bedoone hich warning); `makemigrations --check`
  NO-DRIFT.
- `check:nav` NAV-OK; `build` OK; `node --check` 3 static demo OK.

## 2026-10-15 — Mockups 4/5/6 (user photos 1-2-3)

### Changed

- Aks ghabli (Wikimedia) pak؛ aks haye karbar `tamir/aks/1-3` → `public/images/`
  (1920×1080, jam ~600KB): hero=1، درباره=2، مراحل=3، login-bg=3 (decorative).
- Landing mesl 4: hero-badges row، services-head khat‌دار، card icon‌دار (lucide)
  + link «رزرو این خدمت»، strip 4-item (bedoone adad jal'i)؛ CTA/phone jal'i na.
- BookingFlow mesl 5 (jadid, estefade dar landing + panel): khedmat → taghvim
  mahane (Jalali label, Tehran, gozashte-disable) → chip saat 08–17 → confirm
  ba jam‌bandi؛ overlap guard backend haman.
- Login mesl 6: form card dark + dokme pill sefid full-width + aks side؛
  logic/tab/password-toggle haman.

### Verified

- `check:nav` NAV-OK; `build` OK (3 aks to `dist/`). No browser test.

## 2026-10-15 — 3 photos, no captions

### Changed

- Caption haye «تزئینی/به‌زودی» az zir aks ha pak shod.
- 3 aks motafavet (hame local `public/images/`, hich external URL):
  hero `garage-hero.jpg` (CC0) • درباره `engine.jpg` (public domain) •
  مراحل `mechanic.jpg` (CC BY-SA 4.0) — lazy + alt + dims.
- Credit yek khat to footer (bedone clutter zir aks).

### Verified

- `build` OK (3 aks to `dist/images/`); JPEG magic OK.

## 2026-10-15 — Real photo on site (CC0)

### Added

- `public/images/garage-hero.jpg` (124KB, 1280px, Wikimedia Commons CC0 public
  domain, no attribution required — vintage car in dim garage): hero (eager +
  alt + dims + honest caption), login visual bg (decorative + overlay), about
  (lazy + alt). No random URLs, no fake claims (caption: decorative).

### Verified

- `build` OK (image in `dist/images/`); JPEG magic OK.

## 2026-10-15 — LoginLanding premium + modal/button system

### LoginLanding (logic/API/route untouched, no new deps, no images)

- Night tokens (`--night*`, `--amber`) scoped to landing/auth; panel untouched.
- Landing dark cinematic: hero 3rem + prompt copy + CTA rezerv/moshahde-khadamat,
  service/trust/process/passport/FAQ/footer restyled, sticky bar amber.
- Motion: Reveal (whileInView once, reduced-motion off) on sections + stagger
  cards/steps; hero fade/slide + slow zoom + delayed CTA + button hover/tap.
- Login 2-col desktop (visual panel CSS-only + form card), mobile compact;
  password show/hide (staff + register x2); all fields/tabs/?register/?next kept.
- No fake data added; QR/reviews/booking logic unchanged.

### Modal system (UI-only, behavior kept)

- Button classes: danger/success/sm/icon-btn/btn-loading + active-press (no jump);
  applied: CrudPage edit/delete, invoice finalize/cancel, providers delete.
- Modal: blur backdrop (+fallback), sm/md sizes, head+X/foot structure, msg
  animations; CrudPage modal → FormModal (Escape + focus return + aria).
- ConfirmDialog (alertdialog, focus-cancel default, Escape) replaces 3
  window.confirm: CrudPage delete, invoice cancel, provider delete.
- Messages: msg-success vs error-banner + aria-live/role=alert.
- WorkshopSheet: Escape + aria-modal/labelledby + head.

### Verified

- `check:nav` NAV-OK (43/34/45); `build` OK.
- NO browser test (no automation env) — responsive/a11y by CSS/code review only.

## 2026-10-15 — Delivery never misses invoices

### Fixed (bug-e gozaresh‌شده)

- Faktur bedoone link paziresh sabt shode bood (`rec=None`) → delivery khali.
  Fix 2-laye: (1) delivery `other_invoices` (baz hamon khodro, link-nashode) ta
  hengam tahvil poli ja namanad؛ (2) to parvande paziresh bakhsh «فاکتورها» +
  «+ فاکتور جدید برای همین پذیرش» (prefill, owner) ta az manba link beshe.

### Verified

- Backend `panel`: 15/15 OK. `check:nav` NAV-OK; `build` OK.

## 2026-10-15 — Delivery car-based + send to customer

### Changed

- «تحویل خودرو» mashin-mehvar shod: entekhab khodro (search pelak) → paziresh
  baz khodkar + gozaresh (tamirat anjam-shode + factor/mande) + chap.
- Dokme «ارسال به مشتری»: `POST /panel/delivery/send/` (staff, customer az
  reception — anti-IDOR) → notification dar panel moshteri. Response delivery
  ham customer/vehicle id+name darad.

### Verified

- Backend `panel`: 14/14 OK (2 new). `check:nav` NAV-OK; `build` OK.

## 2026-10-15 — Findings UI removed (backend kept, no data loss)

### Removed

- UI ایرادها (Findings) kamel pak shod: CrudPage tab + section 3 sheet + relInspection.
  Tab shod «بازرسی‌ها»؛ sheet: ماشین → پذیرش → اجرت.
- Backend dast nakhord (data + test ha mahfuz).

## 2026-10-15 — Sheet-only creation (old add-buttons removed)

### Removed

- Dokme/modal «جدید» joda az 3 tab (پذیرش/کارشناسی/برآورد) + route redirect
  `/inspections` pak shod. Tab ha: namayesh + detail + edit/hazf؛ **hame sabt
  jadid faghat az «برگه کار خودرو»**.

### Verified

- `check:nav` NAV-OK (43 routes, 34 links); `build` OK.

## 2026-10-15 — WorkshopSheet: one modal (car+reception+finding+labor)

### Added

- «برگه کار خودرو» dar safhe تعمیرگاه: mashin entekhab → hamon modal:
  پذیرش (jadid/ba — link parvande) → ایراد فنی (bazrasi jadid + sabt irad) →
  اجرت (sakht bآورد + khotut labor default) + jam. Shagerd: gheymat makhfi.
- Backend: `estimates/?reception=&vehicle=&status=` filter (test). `.modal-lg` CSS.

### Verified

- Backend `panel`: 12/12 OK. `check:nav` NAV-OK; `build` OK.

## 2026-10-15 — Estimates tab (labor/price in workshop)

### Added

- Tab 3 «برآورد و اجرت» dar safhe تعمیرگاه: list + ساخت برآورد (پذیرش/خودرو/
  تخفیف) + اقلام قطعه/**اجرت**/خدمت + جمع + وضعیت تأیید مشتری.
  مالک کامل؛ شاگرد فقط وضعیت (قیمت مخفی — backend strip).
- Backend: `?estimate=` filter + `EstimateApprenticeSerializer` (strip lines/total/discount).
- CrudPage: entekhab پذیرش → خودرو خودکار پر می‌شود.

### Verified

- Backend `panel`: 11/11 OK (2 new). `check:nav` NAV-OK; `build` OK.

## 2026-10-15 — Workshop one page (reception+inspection tabs)

### Changed

- `/receptions` shod safhe yekparche «پذیرش و کارشناسی» (2 tab: پذیرش‌ها |
  کارشناسی و عیب‌یابی، ba `?tab=` URL)؛ item menu ham yeki shod.
- `/inspections` ghadimi → redirect be tab (check-nav REDIRECT_OK + mostanad).

### Verified

- `check:nav` NAV-OK (44 routes, 34 links); `build` OK.

## 2026-10-15 — Linked customer↔vehicle selects

### Changed

- Form haye moshteri+mashed (پذیرش، تعمیر، فاکتور، نوبت) do-tarafe link shodand:
  moshteri → faghat mashin haye khodesh (`?customer=` vagheyi)؛ mashin →
  moshteri auto + lock روی مالک (ba name/mobile)؛ taviz moshteri → reset mashin.
- `ModelSelect`: `params` + `disabled` + `lockedLabel`.

### Verified

- `check:nav` NAV-OK, `build` OK (backend filter ghablan test-shode).

## 2026-10-15 — No more codes: searchable selects everywhere

### Changed

- Tamam «کد مشتری/خودرو/پذیرش/فاکتور/...» ha dar hame form ha (12 safhe) shod
  **select jost-o-joo-sho**: ba name/mobile/pelak search kon, entekhab kon.
- Component jadid `ModelSelect` (server-search `?search=` ya filter mahali) +
  preset ha `relOptions` (customer/vehicle/reception/inspection/invoice/supplier/segment/part/account).
- `CrudPage` modal: field haye `optionsUrl` khodkar ModelSelect mishavand.
- `PurchaseDetail` (ghlam) + `RepairDetail` (masraf) ham select ghat'e shodand.

### Verified

- Live smoke 8124: 9 endpoint (shamel `?search=`) hame 200. `check:nav` NAV-OK, `build` OK.

## 2026-10-15 — Customer+vehicle one-place form

### Added

- Staff `/customers`: dokme «+ مشتری جدید با خودرو» — ye form (moshteri + mashin
  hamonja): POST customer (bad az tayed server) بعد POST vehicle ba code haman
  moshteri؛ age mashin khata bokhore moshteri mimanad + link parvande (sadeghane).
- `CustomerDetail`: form «+ افزودن خودرو همین‌جا» (customer fixed) + refresh list.
- Backend taghiri lazem nabood (staff create har do API ghablan test-shode).

## 2026-10-15 — Upcoming fix: Jalali-year bug + Tehran date

### Fixed (bug-e gozaresh‌شده)

- «نوبت‌های آینده» khali bood: 2 nobat ba sal **1405** (Jalali be jaye Miladi) zakhire
  shode boodand → moghayese string `"1405.." < "2026.."` hame ra hazf mikard.
  Data fix: 1405-07-25 → 2026-10-17, 1405-07-26 → 2026-10-18 (test data).
- Backend `Appointment.clean`: tarikh gozashte/door (>1 sal) → 400 ba payam
  «میلادی وارد کنید» (az takrar ba bait).
- Frontend: emrooz Tehran (na UTC) + namayesh Jalali (fa-IR) dar dashboard/upcoming،
  panel moshteri، detail + `min=today` dar form haye rezerv.

### Verified

- Backend `appointments`: 7/7 OK. Live smoke 8123: 2 accepted + names. `build` OK.

## 2026-10-15 — Bot auto-link (mobile → chat_id)

### Added

- Customer `telegram_chat_id` / `bale_chat_id` (migration `customers/0004` applied to real DB) + read-only in API + badges in CustomerDetail.
- Bot webhook `POST /api/v1/integrate/bots/:kind/:secret/webhook/` (public, secret-in-URL auth, always 200): /start → contact keyboard; contact/text mobile → auto-link chat_id to customer by mobile/mobile2; unknown number → guidance (no fake link).
- `POST /integrate/providers/:id/webhook/` (owner): generates secret + setWebhook via BACKEND_PUBLIC_URL (.env.example); UI button + URL display in ProvidersPage.
- `send_message` resolves recipient from linked chat (telegram/bale) or mobile (sms); honest failed when nothing linked.

### Verified

- Backend `integrations customers`: 20/20 OK (6 new bot tests).
- `check:nav` NAV-OK (44 routes); `build` OK.

## 2026-10-15 — Real Telegram/Bale/SMS + midnight digest

### Added

- Real providers (stdlib urllib, no new deps): telegram Bot API, Bale Bot API,
  Kavenegar SMS — config per provider in DB (`admin_to` per channel for midnight
  digest); console fallback when unconfigured; honest sent/failed (tokens redacted).
- `retry/` fixed: واقعاً دوباره ارسال می‌کند (ghablan fake-sent bood).
- Provider `config` write-only + `configured` flag (tokens never read/logged).
- Midnight digest (00:00 Tehran): `send_daily_digest()` — operational stats (no money),
  admin `digest` notification (visible in اعلان‌ها) + send to sms/telegram/bale
  (skipped honestly if unconfigured); idempotent 1/day; `POST /auto/digest/send/`
  (owner) + `--digest` cron flag + Task Scheduler docs.
- UI: `/providers` page (create/toggle/config/test-send, owner) + menu item;
  notifications `?kind=` filter + «خلاصه روزانه ۱۲ شب» test button with per-channel status.

### Verified

- Backend `automation integrations`: 18/18 OK (8 new).
- `check:nav` NAV-OK (44 routes); `build` OK.

## 2026-10-15 — Appointment approve in list + notify customer

### Fixed (bug-e gozaresh‌شده)

- Dokme «تأیید» faghat dakhel detail bood (list nadash): hala بالای `/appointments`
  panel «در انتظار تأیید» hast ba dokme مستقیم تأیید/رد + جزئیات (faghat malek).
- Accept/reject hich elani be moshteri nemidad: hala backend dar accept/reject
  `Notification(kind=appointment)` baraye customer misazad (bedone duplicate) —
  moshteri dar `/my` → اعلان‌ها mibinad.

### Verified

- Backend `appointments`: 6/6 OK. `check:nav` NAV-OK, `build` OK.

## 2026-10-15 — Customer add-vehicle + appointment visibility fix

### Fixed (bug-e gozaresh‌شده)

- Nobat-e moshteri dar panel admin dide nemishod: elat — safhe `/appointments`
  sotun moshteri نداشت (booker namar'i) + filter `?status=` UI be backend ignore
  mishod + dashboard faghat nobat **emrooz** ro mishmord (nobat ayande dide
  nemishod). Fix: `?status=` backend vagheyi + `customer_name`/`customer_mobile`
  dar list + sotun مشتری dar staff + bakhsh «نوبت‌های آینده» dar dashboard.

### Added

- Moshteri mitavanad khodro ezafe konad: `POST /vehicles/` baraye customer
  (customer/status force سمت سرور، anti-IDOR؛ km aval → MileageEvent manual) +
  form «+ افزودن خودرو» dar `/my` + entekhab khodro dar rezerv nobat.
- Test: staff sees self-booking (id + name + status filter); customer create own /
  ignore other customer+status / no update-delete.

### Verified

- Backend `appointments vehicles`: 18/18 OK. `check:nav` NAV-OK, `build` OK.

## 2026-10-15 — Customer register with password (no SMS needed)

### Added

- Backend `POST /api/v1/auth/register/` {phone, password, name} → 201 {token}:
  new numbers only (existing user/customer/staff phone → 400 anti-takeover),
  role always CUSTOMER (escalation ignored), Django password validation,
  `register: 10/hour` throttle, audit `customer.register`.
- Backend `POST /api/v1/auth/password/` (auth): OTP customers set password, then
  login via `/auth/token/` like staff.
- Login 3 tabs: مشتری (پیامک) | ثبت‌نام (رمز) | ورود با رمز (staff + customer);
  `?register=1` opens register tab; MyPanel has set-password box.

### Verified

- Backend `accounts`: 25/25 OK (17 old + 8 new register/password tests).
- `npm run check:nav` NAV-OK; `npm run build` OK.

## 2026-10-15 — Login redesign + customer self-register (register)

### Added

- Backend `POST /auth/otp/verify/` accepts optional `name` (2–60 chars): used only
  to create or complete placeholder customer names; real names never overwritten.
- Login page redesigned (card, tabs, 2-step OTP with name field, LTR phone/code,
  motion, `?register=1` + `?next=` support, auto-redirect when already logged in).
- Landing booking CTA → `/login?register=1&next=/my` ("ثبت‌نام و رزرو نوبت").

### Verified

- Backend `accounts`: 17/17 OK (14 old + 3 new name tests).
- `npm run check:nav` NAV-OK; `npm run build` OK.

## 2026-10-15 — UI/UX completion (uiuxprompet)

### Added

- Role-aware dashboard (apprentice: ops-only, no finance calls), real quick-action navigation, today's appointments.
- AppLayout: Escape-to-close drawer + focus return, role-aware bottom-nav with icons, global 403 banner, `aria` improvements.
- MyPanel: trade-lists + own notifications tabs (both customer-readable), honest note for OwnerOnly finance/loyalty.
- Real server search: vehicles/parts/categories/suppliers/trade-lists + findings `?severity=` backend filter.
- Modals replace `prompt()` (referral qualify, message retry); retry buttons (Reports/Debts/AI/Users); Users search; AI pagination; Debts search.
- Landing: Process/Passport/Transparency/Warranty/WhyUs/Club/Location sections + sticky mobile bar + JSON-LD + twitter meta + nav links.
- CSS: 44px touch everywhere, `:focus-visible`, `.ltr`, `.skeleton`, landing grids.

### Verified

- `npm run check:nav` NAV-OK (43 routes, 34 links, 45 imports); `npm run build` OK.
- Backend `vehicles inventory inspections`: 25/25 OK. Full suite previously 112/112.
- Lesson: `check:nav` regex counts `to:` — bottom-nav uses `path:` to avoid false duplicates; Vite `link[rel=canonical]` with `/` breaks build (removed).

## 2026-10-13 — Admin sidebar completion (adminprompet)

### Added

- 11-group collapsible sidebar (icons, auto-open, mobile drawer, role gating) + 43 routes + ~28 real pages (CrudPage infra: search/filter/pagination/modal/delete-confirm, all post-server-confirm).
- New APIs: `auth/shops/`, `auth/users/` (OwnerOnly), `inventory/transactions/` (staff read), `inventory/price-history/` (owner read) + tests.

### Verified

- `npm run check:nav` NAV-OK (43 routes, 34 links, 45 imports); `npm run build` OK.
- Backend 112/112; live smoke: login + 12 endpoints 200.
- Lesson: new migrations must run on real `db.sqlite3` (`migrate`) — test-DB migrates separately (2 live 500s caught & fixed this way).

## 2026-10-13 — Master audit completion (masterprompet)

### Audit

- `docs/AUDIT.md`: full spec-vs-code report (P0/P1/P2/BLOCKED/deferred).

### Fixed (P0, all with proving tests)

- Payment idempotency mismatch → 400; atomic + locked writes; overpayment → 400; cancel-with-payments → 400; invoice `status` read-only; item guards pre-save.
- Assistant vehicle-link IDOR → 403; notification forge → forced-own; appointment hijack → 403 + ownership; customer API staff-only writes.
- Frontend: `?page_size=` honored (was silently first-20); `/dashboard` staff-only; 401 → logout+redirect; MyPanel busy guards; no fake zeros on failure.

### Added

- Trade-price versioned lists; reception photos + MEDIA; real entry QR; AuditLog + hooks; throttles + prod fail-fast; `requirements.txt`; `run_automation` command; React booking/QR/AI-box/validation hardening.

### Verified

- Backend 109/109 (50 + 59 batches); `npm run build` OK; prod fail-fast halts as designed.

## 2026-10-12 — Customer panel + isolation fix + PWA draft

### Fixed (security)

- `vehicles/` + `mileage/` had no customer scoping (any customer could
  list/create/edit all vehicles). Now: staff full, customer own-only
  (write → 403, other's → 404). 5 new isolation tests.

### Added

- React: OTP tab in Login, `/my` MyPanel (profile, own vehicles + passport +
  history, pending estimates approve/reject/defer, own appointments +
  self-booking without customer id).
- PWA draft: `manifest.webmanifest`, `sw.js` (static cache-first,
  API network-only, non-GET never cached), `offline.html`.

### Verified

- `vehicles` 10/10, `panel` 5/5 OK; live smoke as customer: vehicles count=1,
  passport 200, other's 404, self-book 201 (customer auto); test rows cleaned.
- `npm run build` OK (MyPanel 5.37KB, manifest/offline/sw in `dist/`).

## 2026-10-12 — Production hardening + backup

### Added

- Env-based settings (`DJANGO_SECRET_KEY`/`DJANGO_DEBUG`/`DJANGO_ALLOWED_HOSTS`,
  `CORS_ALLOW_ALL_ORIGINS`/`CORS_ALLOWED_ORIGINS`, secure cookies + HSTS when
  `DEBUG=False`); dev defaults unchanged. `.env.example` + `backups/` gitignore.
- `backend/backup.py`: online-safe SQLite backup + media copy, retention
  (`--keep`), `--restore` (saves current first).

### Verified

- `check` OK in dev + prod-mode env; backup + restore round-trip OK;
  `accounts` 11/11 OK.

## 2026-10-12 — Customer OTP auth

### Added

- `POST /api/v1/auth/otp/request/` + `POST /api/v1/auth/otp/verify/`:
  6-digit code (SHA256-hashed, never in response), 5-min expiry, 5-attempt
  lock, 3-requests/hour limit, staff-phone 403, auto customer link + token.
  Delivery via `send_message("sms")` (console in dev, MessageLog always).

### Verified

- 8 new OTP tests + full `accounts` suite 11/11 OK.

## 2026-10-12 — Landing booking wiring + admin registration

### Added

- `landing/` booking: staff-mode live POST to `POST /api/v1/appointments/`
  (token from board/dashboard login + customer id, Persian service-label→code
  map, overlap/401 honest messages). Anonymous keeps local request + spam
  guard; public self-booking still waits on OTP auth (TODO).
- Django admin: registered models for 15 apps (50 models in admin index).

### Verified

- Live smoke on 127.0.0.1:8001: staff POST → 201, duplicate → 400 overlap,
  anon → 401, bad service → 400; test rows cleaned.
- `manage.py check` OK; `landing/app.js` + `dashboard/app.js` + `board/app.js`
  `node --check` OK; `frontend/` `npm run build` OK (2388 modules).

## 2026-10-07 — CORS for file:// frontend

### Fixed

- Browser blocked live login (preflight without CORS headers looked like
  "server down"). Added `django-cors-headers`, dev-open (`*`), verified
  `Access-Control-Allow-Origin: *` on preflight.

## 2026-10-07 — Dashboard drawer + board live wiring

### Added

- `dashboard/` live mode: token login, KPI mapping (finance summary +
  workshop/invoice/stock), all 7 endpoints verified 200

### Changed

- `dashboard/`: sidebar is now a slide-in drawer from the right on all sizes
  (hamburger + backdrop + Esc + link-click close)

## 2026-10-07 — Board wired to live API

### Added

- `board/`: token login bar, live/demo mode pill, quick-create reception sheet,
  drawer repair-order list, server-side move validation toasts

### Verified

- JS syntax (`node --check`) OK; live smoke: create → move → skip-blocked(400)
  → repair-orders filter; test data cleaned; server stopped

### Fixed

- `dashboard/app.js` quote bug (`class='st-ok'` inside single-quoted string broke
  the whole script → dashboard rendered half/empty); verified with node --check

## 2026-10-07 — Full backend phases 1–11

### Added

- Backend scaffold (Django 6.1 + DRF + SQLite, token auth, Asia/Tehran)
- Accounts roles (owner/apprentice/customer), customer-profile link, Shop model
- Customer + Vehicle + MileageEvent ledger (lower-km rejection)
- Reception 8-step flow (auto mileage, vehicle status sync)
- Inspection + items + findings, RepairOrder 7-step machine
- Diagnostics (OBD device, session, ECU, DTC) + vehicle history timeline
- Inventory ledger (negative-block, audited override, PO receive, price history)
- Finance (snapshot invoice, finalize/cancel, idempotent payments, expenses)
- Panel backend (estimate, audited approval, warranty check, passport, delivery)
- Engagement (loyalty, referral anti-abuse, segments, campaign funnel)
- Automation (notifications, service-due generator, rule runner + cooldown)
- Integrations (provider abstraction, payment intent)
- AI assistant (guidance + safety engine, mechanic summary)
- Appointments (overlap guard), reports overview
- Static frontends: landing, dashboard demo, board demo
- Docs system (this directory)

### Fixed

- RepairOrder number missing from create response
- Inventory prefetch-cache staleness in PO receive
- Consume override accepted without reason
- Finance serializer missing `items` field
- Payment unique-key collision on empty keys
- Reports ORM aggregate expression rewritten in Python
- Appointment customer field for customer-users
- Windows console Unicode crash in console message backend

### Tests

- 72/72 passing (executed 2026-10-07)
