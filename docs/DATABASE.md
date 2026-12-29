# Database (SQLite, dev)

Core entities and relations:

- accounts.User (custom) 1—1 Customer (nullable) · M2M Shop · 1—* shops staff
- accounts.Shop 1—* customers.Customer (nullable, multi-shop ready)
- customers.Customer 1—* vehicles.Vehicle, receptions, invoices, appointments
- vehicles.Vehicle 1—* MileageEvent, Reception, Inspection, RepairOrder,
  DiagnosticSession, Estimate, Warranty, Reminder, Appointment
- receptions.Reception 1—* RepairOrder, Inspection, Estimate, Invoice
- repairs.RepairOrder 1—* RepairStatusEvent, RepairOperation
- inspections.Inspection 1—* InspectionItem, Finding
- diagnostics: DiagnosticSession 1—* ECU 1—* DTC
- inventory: Part 1—* InventoryTransaction, PartPriceHistory, PurchaseItem
- inventory: Supplier 1—* PurchaseOrder 1—* PurchaseItem
- finance: Invoice 1—* InvoiceItem, Payment (key unique)
- panel: Estimate 1—* EstimateLine, 1—1 Approval; Warranty
- engagement: LoyaltyAccount 1—* LoyaltyTransaction; ReferralEvent;
  Segment 1—* Campaign 1—* CampaignRecipient
- automation: AutomationRule 1—* AutomationExecution; Notification; Reminder
- integrations: MessageProvider 1—* MessageLog; PaymentIntent → finance.Payment
- assistant: Conversation 1—* Message
- appointments.Appointment

## Workflow fields (2026-10-21)

- `Reception.status` choices: reception, diagnosis, repair, waiting_part, testing,
  ready, delivered (`waiting_approval` removed and migrated to `repair`).
- `RepairOrder`: `number` (`RO-000001`), waiting fields (`waiting_reason`,
  `part_name`, `part_eta`, `waiting_since`), test fields (`test_passed`,
  `test_result`, `test_notes`, `tested_by`, `tested_at`). Unique constraint
  `uniq_repairorder_reception` enforces one repair order per reception.
- `RepairStatusEvent`: from/to status, reason, part name/ETA, user, timestamp.
- `RepairOperation`: kind (`diagnosis`/`work`/`note`), text, user, timestamp.

## Constraints

- Unique numbers (REC-/RO-/INV-), unique VIN/payment-key/referral-code,
  positive prices/qtys, FK PROTECT on financial links, mileage lower-km rejection.
- One open reception per vehicle is enforced **in the API transaction**
  (vehicle row lock + check), not by a DB constraint: historical data contains a
  vehicle with two open receptions, so a constraint would fail the migration.
- Status transitions are validated in `repairs/services.py`; status fields are
  read-only in serializers.
- Soft delete: not implemented (deletes restricted by PROTECT; TODO).
