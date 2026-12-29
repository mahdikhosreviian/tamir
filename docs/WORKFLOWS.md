# Workflows

## Canonical workshop flow (single source of truth)

`Reception.status` is the only status that drives the workshop. `RepairOrder.status`
and `Vehicle.status` are **derived** from it by `repairs/services.py`; they are never
edited directly (both are read-only in the API).

```
reception → diagnosis → repair → testing → ready → delivered
                ↓           ↓
             waiting_part ←┘ (then back to repair)
```

| From | Allowed next |
|---|---|
| reception | diagnosis, repair |
| diagnosis | repair, waiting_part |
| repair | waiting_part, testing |
| waiting_part | repair |
| testing | repair, ready |
| ready | delivered, testing (legacy retest only) |
| delivered | — |

- **reception** — car accepted; auto MileageEvent, vehicle `in_shop`, `REC-YYYY-NNNNN`.
  A RepairOrder is created automatically in the same transaction (`RO-000001`).
- **diagnosis / repair** — staff records diagnosis/work notes via RO operations.
- **waiting_part** — requires `reason` or `part_name`; optional `part_eta`
  (`YYYY-MM-DD`). Shown in active list, dashboard and customer panel.
- **testing** — entering this stage clears any previous test result. The final test
  is recorded with `POST /repair-orders/:id/test/` (`passed`, `result`, `notes`).
  Failed → back to `repair`; passed → `ready`.
- **ready** — only reachable after `test_passed is True`.
- **delivered** — owner only; requires `ready` + successful test; idempotent for an
  already delivered reception. On the first delivery, a notification with the completed
  repairs, invoice items and totals is created automatically in the customer panel
  (`/my`); it can be resent manually from the casefile or delivery page.

## API rules

- Status changes only via `POST /receptions/:id/status/` and `POST /receptions/:id/deliver/`.
  `PATCH /receptions/:id/` and `PATCH /repair-orders/:id/` cannot change status/test fields.
- `POST /receptions/` is transactional and row-locks the vehicle to block a second
  open reception (double click). There is no DB unique constraint because historical
  data already contains a vehicle with two open receptions; the guard is app-level.
- `GET /receptions/active/` returns the active work queue (not delivered) with
  search/status/ordering, waiting details, last operation, estimate summary, repair info.
- `GET /receptions/:id/casefile/` returns the unified case: reception, customer,
  vehicle, repair, status timeline, operations, photos, consumed parts, estimate and
  invoices. Prices/invoices are owner-only; apprentice sees estimate id/status only.

## Money & delivery

1. Owner may create an estimate from the casefile (optional) and add lines via the
   estimates tab / WorkshopSheet.
2. Invoice is created against customer/vehicle/reception; items/payments unchanged.
3. Delivery page (`/delivery`, owner only) shows status, test result, `can_deliver`,
   reception invoices and other open invoices of the vehicle, prints/sends the report,
   and performs the final delivery with a confirmation.
4. Warranty / service reminders / loyalty remain downstream and unchanged.

## Key guards

- km lower than last → 400; invalid status jump → 400.
- waiting_part without reason/part name → 400; invalid ETA → 400.
- ready without successful test → 400; delivery by apprentice → 403.
- Negative stock → 400 unless `override` + reason (owner, audited).
- Finalized invoice immutable (cancel + replace instead).
- Customer sees only own open cases (`/panel/my-cases/`), with no prices.
- Legacy `ready` cases without a test result can move back to `testing`
  (`ready → testing`) solely to record the mandatory test, then deliver.
