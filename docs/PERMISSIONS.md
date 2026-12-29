# Permissions matrix

Roles: `owner` (full) · `apprentice` (technical ops) · `customer` (own data only).

| Area | owner | apprentice | customer |
|---|---|---|---|
| customers | all | all | own record only |
| vehicles / mileage / history | all | all | via panel scoping (own vehicles) |
| receptions / inspections / repairs / diagnostics / casefile | all | all | 403 |
| reception status / repair test / operations | all | all | 403 |
| final vehicle delivery (`receptions/:id/deliver/`, `/delivery`) | all | 403 | 403 |
| inventory parts / consume | all | all (purchase_price hidden) | 403 |
| suppliers / purchase orders | all | 403 | 403 |
| finance (invoices/payments/expenses/summary) | all | 403 | 403 |
| estimates (create) | staff | staff | 403; approvals: own only |
| warranties | staff | staff | via passport (own) |
| passport | staff | staff | own only |
| customer live cases (`panel/my-cases/`) | 403 | 403 | own only (no prices) |
| engagement / campaigns | all | 403 | 403 |
| automation rules / executions | all | 403 (notifs: own) | own notifs |
| integrations | all | 403 | 403 |
| AI conversations | all | all | own only |
| appointments | all | all (+accept/reject owner) | own only |
| reports | all | 403 | 403 |

Verified by API tests (401/403 cases incl. customer-A-vs-B isolation and
apprentice-vs-owner delivery). Backend enforces everything; UI hiding is never
the control (rule 4). Apprentice also sees no estimate prices/invoices in the casefile.
