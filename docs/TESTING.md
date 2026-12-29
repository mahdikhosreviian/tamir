# Testing

## Backend

Run from `backend/`:

```powershell
$env:PYTHONIOENCODING="utf-8"
.\venv\Scripts\python.exe manage.py test
```

Targeted workflow suites:

```powershell
.\venv\Scripts\python.exe manage.py test repairs receptions panel
```

### Latest verification — 2026-10-21 (executed, local)

- **Full suite: 162 passed, 0 failed** (200s; an earlier run hit a 420s shell
  timeout, not a test failure).
- Targeted workflow suite: 27 passed (repairs + panel) after delivery-report change.
- Covers: auto repair-order per reception, transactional duplicate-open guard,
  canonical status transitions, invalid jumps, waiting-part reason/ETA validation,
  test stage + required result, failed test returning to repair, ready/delivery
  gating, owner-only delivery, active queue search/status/ordering, unified casefile
  with owner-vs-apprentice finance visibility, photo validation, RO operations,
  read-only status fields, customer `my-cases` isolation, waiting info, and automatic
  delivery report notification (repairs + invoice items, no duplicate on repeat deliver).

## Frontend

Run from `frontend/`:

```powershell
npm run check:nav
npm run build
```

Latest: `check:nav` **NAV-OK (43 routes / 34 menu links / 45 page imports)**,
`build` OK (Vite). No browser tool is available, so no visual/manual claim is made.

## Manual verification

- [ ] Not performed (no browser automation). Before production: page loads, forms,
  validation, loading/empty/error states, mobile + desktop + RTL, no overflow,
  no console errors. Specifically verify: active queue actions, casefile waiting/test
  forms, photo upload, owner delivery from `/delivery`, customer live cases in `/my`.
