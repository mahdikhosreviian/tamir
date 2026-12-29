# UI/UX

Persian / RTL-first, mobile-first. Technical codes (VIN, DTC, plate, numbers)
render LTR (`.ltr` class). Jalali display is a frontend concern (backend stores standard dates).

- `frontend/` React (Vite): 43 routes, 11-group collapsible sidebar (role-gated),
  mobile drawer (Escape + focus-return), bottom-nav role-aware (staff 4 items),
  global 403 banner (`tamir:forbidden`), 401 auto-logout. Touch targets 44px
  (`--touch`), `:focus-visible` ring, `prefers-reduced-motion` respected.
- Dashboard role-aware: owner sees finance + ops; apprentice sees ONLY ops
  (no finance API call at all — no fake zeros, honest "بدون مالی" mode).
  Quick actions navigate to real routes. Today's receptions/appointments counted.
- Customer `/my`: profile/vehicles/passport/history/estimates-approve/self-booking
  + trade-lists (readable) + own notifications. Finance/loyalty are OwnerOnly —
  honestly hidden with note, no fake data.
- Lists: CrudPage (search/filter/pagination/modal/delete-confirm, post-server-confirm).
  Real server search now: vehicles (brand/model/plate/vin), parts (name/part_number/brand),
  categories/suppliers (name/phone), trade-lists (name). Findings has real
  `?severity=` filter (backend added). Debts/Users/AI have retry + search + pagination.
  No `prompt()` — qualify/retry use real modals.
- Landing (`/`): Navbar/Hero/Trust/Services/Process(7 steps)/Passport/Transparency/
  DashboardPreview/Warranty/AI/Appointment/Club/Reviews(honest empty)/WhyUs/About/
  QR/Location/FAQ/Footer + sticky mobile bar (تماس/رزرو/ورود) + JSON-LD AutoRepair
  + twitter/OG meta. No fake stats/reviews/numbers. Contact details honest note
  (real phone/address live in owner settings; no public shop API yet — TODO).
- Design tokens: `src/styles/tokens.css` (primary/secondary/accent/bg/surface/text/
  muted/success/warning/danger + `--touch:44px` + radius/shadow). Shared components:
  Button/Input/Select/Modal/Drawer/Table/Badge/Tabs/Pagination/Toast/Confirm/Empty/
  Skeleton(`.skeleton`)/Loading/ErrorBanner/FileUpload/Search/Filter.
- Camera: BLOCKED — no backend model/API, so no fake live-view UI (per AUDIT).
- Landing CMS: no backend API — static honest content + TODO in settings page.
- Known gap: manual browser verification (desktop+mobile+RTL+no-overflow) not yet
  performed — `check:nav` + `build` + backend tests are the executable equivalent.
