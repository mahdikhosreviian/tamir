# Decisions

## DEC-001 — Landing first

Date: 2026-10-07 · Status: Accepted

Context: spec roadmap puts landing at Phase 13, but a public entry point was
needed early for look-and-feel validation.

Decision: built `landing/` first as static RTL page.

Consequences: none on backend; booking wiring pending (TODO).

## DEC-002 — Stack: Django 6.1 + DRF + SQLite, static frontend

Date: 2026-10-07 · Status: Accepted

Context: user chose Django + SQLite for `tamir/backend`, independent of
previous projects.

Decision: modular monolith, SQLite for dev, plain HTML/CSS/JS frontends with
demo JSON until API wiring.

## DEC-003 — Adjacent-only status transitions

Date: 2026-10-07 · Status: Accepted

Context: spec requires blocked invalid transitions without over-complexity.

Decision: reception (8 steps) and repair orders (7 steps) move one step at a
time; enforced in model `clean`/`save` + API layer.

## DEC-004 — No docs/ bloat

Date: 2026-10-07 · Status: Accepted

Context: spec demands a full docs tree; repo rules forbid unrequested docs.

Decision: docs created only after explicit user request; kept concise and
synchronized with verified state.
