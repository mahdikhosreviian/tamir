# Deployment (production, Ubuntu/Debian VPS)

Target stack (verified config in `deploy/`):

```text
Browser -> nginx (443, TLS) -> /            -> frontend/dist (React SPA)
                            -> /api/, /admin/ -> gunicorn 127.0.0.1:8001 (Django)
                            -> /static/       -> backend/staticfiles (collectstatic)
                            -> /media/        -> backend/media (uploads)
                            -> PostgreSQL 16 (local, 127.0.0.1)
```

Server sizing: **2 vCPU / 4 GB RAM / 20 GB SSD** is plenty for one shop.
Build the frontend on your own machine (the server does not need Node).
Keep an eye on `backend/media/` (photos/videos up to 10 MB each) and store
backups off the server.

Paths used below: app `/srv/tamir`, service user `tamir`, domain `tamir.example.com`.

---

## Fast path (one command on the server)

Prerequisites:

- Ubuntu 24.04 VDS, DNS **A record** for your domain already points to the server IP.
- Run the upload from a network that can SSH to the server. This provider's
  Linux SSH (port `9011`) only answers Iranian IPs; from other networks the TCP
  connection opens but the SSH banner times out.
- Build `frontend/dist` locally first (`npm ci && npm run build`).

1. Build the deployment archive on Windows (project root `C:\path\to\project\tamir`):

```powershell
powershell -ExecutionPolicy Bypass -File deploy\package.ps1
```

This creates `%USERPROFILE%\tamir-deploy.tar.gz` with the built frontend and
`backend/data.json` (a dump of the current SQLite data; it contains password
hashes and API tokens, so delete the archive after upload).

2. Upload it (pscp asks for the root password):

```powershell
pscp -P 9011 "$env:USERPROFILE\tamir-deploy.tar.gz" root@203.0.113.10:/srv/
```

3. On the server, extract:

```bash
mkdir -p /srv/tamir
tar -xzf /srv/tamir-deploy.tar.gz -C /srv
```

4. First deploy only: the archive excludes `backend/media` so later uploads
   never overwrite server photos. If `backend\media` has files, copy them once
   from Windows **before** bootstrap (so ownership is fixed by the script):

```powershell
pscp -P 9011 -r backend\media root@203.0.113.10:/srv/tamir/backend/
```

5. Run the bootstrap (exact domain that points to the server IP):

```bash
bash /srv/tamir/deploy/bootstrap.sh yourdomain.com you@email.com
```

`bootstrap.sh` installs the packages, creates the PostgreSQL database and
`backend/.env`, builds the venv, runs migrations/collectstatic, imports
`data.json` (only when the database has no users), creates an `admin` user when
needed, installs systemd units + nginx, and obtains a Let's Encrypt certificate.
It prints the generated admin password at the end.

6. Immediately change the root password that was shared in chat and install an
   SSH key. The rest of this document is the detailed/manual reference and the
   update workflow.

---

## Android app (APK / PWA)

See `docs/APK.md`. The site is already an installable PWA; a real APK is a
Trusted Web Activity wrapper built **after** HTTPS is live (PWABuilder or
Bubblewrap). TWA uses the deployed origin, so no CORS changes are needed.

---

## 0) Local prep (Windows)

1. Create the frontend production env and build:

```powershell
cd tamir\frontend
Copy-Item .env.production.example .env.production
npm ci
npm run check:nav
npm run build
```

`.env.production` must contain `VITE_API_URL=/api/v1` (same-origin via nginx).
Verify the build does not contain localhost:

```powershell
Select-String -Path dist\assets\*.js -Pattern "127.0.0.1:8001"
```

2. Upload code (includes `frontend/dist`, excludes local junk). From `C:\path\to\project`:

```powershell
ssh root@SERVER_IP "mkdir -p /srv/tamir"
rsync -avz --exclude "venv" --exclude "node_modules" --exclude "__pycache__" `
  --exclude "db.sqlite3" --exclude "media" --exclude "backups" --exclude "staticfiles" `
  tamir/ root@SERVER_IP:/srv/tamir/
```

No `--delete` on purpose (never delete server media/backups by accident).
Use SSH keys, not passwords, for root.

First deploy only: copy existing uploads (the normal sync above excludes
`media/` so later deploys never overwrite server uploads):

```powershell
rsync -avz tamir/backend/media/ root@SERVER_IP:/srv/tamir/backend/media/
```

If `rsync` is not installed, use WinSCP or `scp -r` instead.

---

## 1) Server base packages

Django 6.1 requires **Python >= 3.12**. Use **Ubuntu 24.04 LTS** (Python 3.12).
On Ubuntu 22.04 (Python 3.10) install Python 3.12 first via the deadsnakes PPA.

```bash
apt update && apt upgrade -y
apt install -y python3 python3-venv python3-dev libpq-dev \
  postgresql postgresql-contrib nginx certbot python3-certbot-nginx \
  rsync ufw
timedatectl set-timezone Asia/Tehran
adduser --disabled-password --gecos "" tamir
usermod -aG sudo tamir
chown -R tamir:tamir /srv/tamir
ufw allow OpenSSH
ufw allow "Nginx Full"
ufw enable
```

`timedatectl` matters: automation timers use server local time (Tehran).

---

## 2) PostgreSQL

```bash
sudo -u postgres psql <<'SQL'
CREATE USER tamir WITH PASSWORD 'CHANGE_ME_STRONG';
CREATE DATABASE tamir OWNER tamir;
ALTER ROLE tamir SET client_encoding TO 'utf8';
ALTER ROLE tamir SET default_transaction_isolation TO 'read committed';
ALTER ROLE tamir SET timezone TO 'Asia/Tehran';
SQL
```

Django connects over TCP `127.0.0.1:5432` with password (`scram-sha-256`),
which is the default in Ubuntu's `pg_hba.conf`.

---

## 3) Backend env + install

```bash
sudo -u tamir bash
cd /srv/tamir/backend
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt
cp .env.production.example .env
chmod 600 .env
```

Generate a real secret and edit `.env`:

```bash
./venv/bin/python -c "import secrets; print(secrets.token_urlsafe(64))"
nano .env
```

Required values:

```ini
DJANGO_SECRET_KEY=<generated>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=tamir.example.com
DB_ENGINE=postgres
DB_NAME=tamir
DB_USER=tamir
DB_PASSWORD=<same as step 2>
DB_HOST=127.0.0.1
DB_PORT=5432
CORS_ALLOW_ALL_ORIGINS=False
CSRF_TRUSTED_ORIGINS=https://tamir.example.com
FRONTEND_URL=https://tamir.example.com
BACKEND_PUBLIC_URL=https://tamir.example.com
```

`DEBUG=False` makes the app fail fast if `DJANGO_SECRET_KEY` or
`DJANGO_ALLOWED_HOSTS` are missing. Secure cookies + HSTS turn on
automatically; nginx terminates TLS and sends `X-Forwarded-Proto`.

---

## 4) Migrate, static, admin user

```bash
cd /srv/tamir/backend
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput
./venv/bin/python manage.py check --deploy
```

`check --deploy` should have no **ERROR** (W008 about SSL redirect is expected:
nginx redirects HTTP→HTTPS; W021 HSTS preload is optional).

Create the admin user **after** the optional data import below (otherwise you
get a duplicate username), and only if the import didn't already bring staff
users:

```bash
./venv/bin/python manage.py createsuperuser
```

### 4b) Import existing SQLite data (optional but important)

The new Postgres database starts empty. If you want the current local data
(customers, vehicles, receptions, users, tokens, invoices...) on the server:

Local (Windows, from `tamir/backend/`):

```powershell
$env:PYTHONUTF8="1"
.\venv\Scripts\python.exe backup.py
.\venv\Scripts\python.exe manage.py dumpdata --natural-foreign --natural-primary `
  --exclude contenttypes --exclude auth.permission --exclude sessions `
  --indent 2 --output data.json
```

Upload `data.json` to `/srv/tamir/backend/`, then on the server (after
`migrate`, before `createsuperuser`):

```bash
cd /srv/tamir/backend
./venv/bin/python manage.py loaddata data.json
./venv/bin/python manage.py shell -c "from accounts.models import User; print('users:', User.objects.count())"
```

`loaddata` resets Postgres sequences automatically. Keep `data.json` private
(it contains password hashes and API tokens) and delete it from the server
after a successful import.

> Prefer a fresh start? Skip this section; the SQLite file stays untouched
> locally as a backup.

---

## 5) systemd (gunicorn + automation)

```bash
sudo cp /srv/tamir/deploy/systemd/tamir.service /etc/systemd/system/
sudo cp /srv/tamir/deploy/systemd/tamir-automation.service /etc/systemd/system/
sudo cp /srv/tamir/deploy/systemd/tamir-automation.timer /etc/systemd/system/
sudo cp /srv/tamir/deploy/systemd/tamir-digest.service /etc/systemd/system/
sudo cp /srv/tamir/deploy/systemd/tamir-digest.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now tamir.service
sudo systemctl enable --now tamir-automation.timer
sudo systemctl enable --now tamir-digest.timer
sudo systemctl status tamir.service
```

Logs: `journalctl -u tamir.service -f` and `journalctl -u tamir-automation.service`.

Gunicorn: 2 workers × 2 threads, bound to `127.0.0.1:8001` only.

---

## 6) nginx + Let's Encrypt

DNS first: create an `A` record `tamir.example.com -> SERVER_IP` and wait for
propagation.

Bootstrap an HTTP-only site so certbot can validate:

```bash
sudo tee /etc/nginx/sites-available/tamir.conf >/dev/null <<'EOF'
server {
    listen 80;
    server_name tamir.example.com;
    root /srv/tamir/frontend/dist;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { try_files $uri /index.html; }
}
EOF
sudo mkdir -p /var/www/certbot
sudo ln -sf /etc/nginx/sites-available/tamir.conf /etc/nginx/sites-enabled/tamir.conf
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d tamir.example.com --redirect
```

Now install the full config from the repo (it already points at the certs):

```bash
sudo cp /srv/tamir/deploy/nginx/tamir.conf /etc/nginx/sites-available/tamir.conf
sudo sed -i 's/__DOMAIN__/tamir.example.com/g' /etc/nginx/sites-available/tamir.conf
sudo nginx -t && sudo systemctl reload nginx
sudo certbot renew --dry-run
```

The full config adds: SPA fallback, `/api/` + `/admin/` proxy, `/static/` and
`/media/` aliases, immutable caching for hashed `/assets/`, no-cache for
`index.html`/`sw.js`, 12 MB upload limit, gzip, and security headers.

---

## 7) Verify

```bash
curl -sS https://tamir.example.com/api/v1/health/        # {"status": "ok"}
curl -sS -o /dev/null -w "%{http_code}\n" https://tamir.example.com/
curl -sS -o /dev/null -w "%{http_code}\n" https://tamir.example.com/admin/login/
```

Browser checks (still required, see `docs/TESTING.md`): landing, staff login,
customer OTP login, dashboard, reception + photo upload, repair flow, invoice,
deep link refresh (e.g. `/staff/receptions`), mobile + RTL, PWA offline page.

---

## 8) Updates (every release)

Local:

```powershell
cd tamir\frontend
npm ci; npm run check:nav; npm run build
cd ..
rsync -avz --exclude "venv" --exclude "node_modules" --exclude "__pycache__" `
  --exclude "db.sqlite3" --exclude "media" --exclude "backups" --exclude "staticfiles" `
  tamir/ root@SERVER_IP:/srv/tamir/
```

Server:

```bash
cd /srv/tamir/backend
./venv/bin/pip install -r requirements.txt
./venv/bin/python manage.py migrate
./venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart tamir.service
sudo systemctl reload nginx
```

The service worker uses network-first navigation, so a new deploy is picked
up on the next page load; no manual cache clearing should be needed.

---

## 9) Backups

`backend/backup.py` supports both databases (SQLite copy / `pg_dump -Fc`) and
copies `media/`. Schedule it as the service user:

```bash
sudo -u tamir crontab -e
```

```cron
0 2 * * * cd /srv/tamir/backend && ./venv/bin/python backup.py --keep 14 >> backups/backup.log 2>&1
```

Restore (stop the app first for Postgres):

```bash
cd /srv/tamir/backend
sudo systemctl stop tamir.service
./venv/bin/python backup.py --restore backups/20261022-020000
sudo systemctl start tamir.service
```

Backups live on the same 20 GB disk — copy them off-server regularly
(e.g. `rsync` to another host or object storage). Without that, disk loss =
data loss.

---

## 10) Bot webhook (optional)

1. Panel → Providers → set Telegram/Bale token + `admin_to`, save.
2. `.env`: `BACKEND_PUBLIC_URL=https://tamir.example.com`, restart `tamir`.
3. Panel → provider page → “ساخت کلید + تنظیم webhook”.
4. Customer sends `/start` → shares phone → chat is auto-linked.

SMS/OTP currently uses the console/log channel unless a real provider is
configured. See `docs/SECURITY.md`.

---

## Production checklist

- [ ] `DEBUG=False`, real `DJANGO_SECRET_KEY`, real `DJANGO_ALLOWED_HOSTS`
- [ ] `CORS_ALLOW_ALL_ORIGINS=False` (same-origin nginx)
- [ ] Postgres reachable, migrations applied, `check --deploy` no errors
- [ ] `collectstatic` done; `/static/` and `/media/` load via nginx
- [ ] HTTPS + `certbot renew --dry-run` OK
- [ ] `frontend/dist` built with `VITE_API_URL=/api/v1` (no localhost)
- [ ] `tamir.service` + both timers enabled
- [ ] Off-server backup copy + restore drill
- [ ] Manual browser verification (desktop + mobile + RTL)
- [ ] Real SMS/payment provider credentials (if enabled)

No Docker/Redis is used by design; add them only if load requires it.
