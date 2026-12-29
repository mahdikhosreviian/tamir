# Security

Enforced (tested): token auth on all `/api/v1/` except health + OTP/QR-public;
throttles (anon/user/OTP/login); prod fail-fast on insecure defaults;
customer OTP (6-digit, SHA256-hashed, 5-min expiry, 5-attempt lock,
3-requests/hour rate limit, staff-phone rejection); vehicle/mileage customer
isolation (own-only read, staff-only write, verified A-vs-B); apprentice
price/override blocks; idempotent finance with mismatch rejection; atomic
writes with row locks (Postgres) ; audit trail (owner-only API + read-only
admin) for finalize/cancel/payment/override/approval; role checks
(owner/apprentice/customer) on every viewset; customer data isolation
(queryset scoping, verified A-vs-B); apprentice cannot see purchase prices,
suppliers, finance, reports; finalized invoices immutable; override actions
require reason + user (audit trail); payment/appointment idempotency keys.

Production hardening now available: Postgres via env (`DB_ENGINE=postgres`),
gunicorn + nginx + HTTPS config (`deploy/`), `DEBUG=False` fail-fast,
secure cookies/HSTS, CSRF trusted origins, closed CORS by default, WhiteNoise
static serving, `.env` support (real env wins), and DB/media backup via
`backup.py` (SQLite copy or `pg_dump`).

Not yet done (TODO): real SMS provider (OTP currently via console channel +
MessageLog), real payment gateway, brute-force protection beyond DRF throttles,
token expiry/revocation, CSP, off-server backup copies, manual browser
verification.

No secrets are committed (`.gitignore` covers `venv/`, `db.sqlite3`, `.env`,
`.env.*`, `media/`, `backups/`, `staticfiles/`).
