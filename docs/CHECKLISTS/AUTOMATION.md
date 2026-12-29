# Checklist — Automation

- [x] Rule model (6 triggers) + runner with cooldown (no duplicate sends tested)
- [x] Service-due generator idempotent; execution log + failure filter
- [x] Reminders CRUD; notifications created per run
- [ ] Background worker (runs are manual API calls for now)
