#!/usr/bin/env bash
# Tamir production bootstrap — Ubuntu 24.04 (Python >= 3.12), run as root.
#
#   bash /srv/tamir/deploy/bootstrap.sh yourdomain.com you@email.com
#
# Assumes the project was uploaded to /srv/tamir and the frontend was built
# locally (frontend/dist/index.html exists). Idempotent enough to re-run.
set -euo pipefail

DOMAIN="${1:-}"
EMAIL="${2:-}"
APP_DIR="/srv/tamir"
APP_USER="tamir"
BACKEND="$APP_DIR/backend"
VENV="$BACKEND/venv"

log()  { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\n\033[1;33mWARN: %s\033[0m\n' "$*"; }
die()  { printf '\n\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

[[ "${EUID}" -eq 0 ]] || die "Run as root (sudo bash deploy/bootstrap.sh DOMAIN EMAIL)"
[[ -n "$DOMAIN" ]] || die "Usage: bash deploy/bootstrap.sh yourdomain.com [you@email.com]"
DOMAIN="${DOMAIN#http://}"; DOMAIN="${DOMAIN#https://}"; DOMAIN="${DOMAIN%%/*}"
EMAIL="${EMAIL:-admin@$DOMAIN}"

[[ -f "$BACKEND/manage.py" ]] || die "Project not found at $APP_DIR. Upload it first (see docs/DEPLOYMENT.md)."
[[ -f "$APP_DIR/frontend/dist/index.html" ]] || die "frontend/dist missing. Build the frontend locally and re-upload."
command -v apt-get >/dev/null || die "This script targets Ubuntu/Debian with apt."

log "Installing system packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get -y upgrade
apt-get install -y python3 python3-venv python3-dev libpq-dev \
  postgresql postgresql-contrib nginx certbot python3-certbot-nginx \
  rsync ufw tar
timedatectl set-timezone Asia/Tehran || warn "Could not set timezone"

python3 - <<'PY' || die "Python >= 3.12 is required (use Ubuntu 24.04)."
import sys
raise SystemExit(0 if sys.version_info >= (3, 12) else 1)
PY

id -u "$APP_USER" >/dev/null 2>&1 || adduser --disabled-password --gecos "" "$APP_USER"
chown -R "$APP_USER:$APP_USER" "$APP_DIR"

log "Generating secrets + .env"
DB_PASS="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"

sudo -u postgres psql -v ON_ERROR_STOP=1 <<SQL
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'tamir') THEN
    CREATE ROLE tamir LOGIN PASSWORD '$DB_PASS';
  ELSE
    ALTER ROLE tamir WITH PASSWORD '$DB_PASS';
  END IF;
END
\$\$;
SELECT 'CREATE DATABASE tamir OWNER tamir'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'tamir')\gexec
ALTER ROLE tamir SET client_encoding TO 'utf8';
ALTER ROLE tamir SET default_transaction_isolation TO 'read committed';
ALTER ROLE tamir SET timezone TO 'Asia/Tehran';
SQL

cat > "$BACKEND/.env" <<EOF
DJANGO_SECRET_KEY=$SECRET_KEY
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=$DOMAIN
DJANGO_LOG_LEVEL=INFO
SECURE_HSTS_SECONDS=31536000
DB_ENGINE=postgres
DB_NAME=tamir
DB_USER=tamir
DB_PASSWORD=$DB_PASS
DB_HOST=127.0.0.1
DB_PORT=5432
DB_CONN_MAX_AGE=60
CORS_ALLOW_ALL_ORIGINS=False
CORS_ALLOWED_ORIGINS=
CSRF_TRUSTED_ORIGINS=https://$DOMAIN
FRONTEND_URL=https://$DOMAIN
BACKEND_PUBLIC_URL=https://$DOMAIN
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=no-reply@$DOMAIN
EOF
chown "$APP_USER:$APP_USER" "$BACKEND/.env"
chmod 600 "$BACKEND/.env"

log "Installing Python dependencies"
sudo -u "$APP_USER" bash -c "cd '$BACKEND' && python3 -m venv venv && ./venv/bin/pip install --upgrade pip && ./venv/bin/pip install -r requirements.txt"

log "Migrating database + collecting static files"
sudo -u "$APP_USER" bash -c "cd '$BACKEND' && ./venv/bin/python manage.py migrate --noinput"
sudo -u "$APP_USER" bash -c "cd '$BACKEND' && ./venv/bin/python manage.py collectstatic --noinput"
mkdir -p "$BACKEND/media"
chown -R "$APP_USER:$APP_USER" "$BACKEND/media" "$BACKEND/staticfiles"

USER_COUNT="$(sudo -u "$APP_USER" bash -c "cd '$BACKEND' && ./venv/bin/python manage.py shell -c 'from accounts.models import User; print(User.objects.count())'" | tail -n 1)"

if [[ "$USER_COUNT" == "0" && -f "$BACKEND/data.json" ]]; then
  log "Importing existing data (data.json)"
  sudo -u "$APP_USER" bash -c "cd '$BACKEND' && ./venv/bin/python manage.py loaddata data.json"
  USER_COUNT="$(sudo -u "$APP_USER" bash -c "cd '$BACKEND' && ./venv/bin/python manage.py shell -c 'from accounts.models import User; print(User.objects.count())'" | tail -n 1)"
fi
rm -f "$BACKEND/data.json"

if [[ "$USER_COUNT" == "0" ]]; then
  log "Creating Mobin (owner) user"
  ADMIN_PASS="$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')"
  sudo -u "$APP_USER" env DJANGO_SUPERUSER_PASSWORD="$ADMIN_PASS" \
    bash -c "cd '$BACKEND' && ./venv/bin/python manage.py createsuperuser --noinput --username Mobin --email '$EMAIL'"
  ADMIN_LINE="Mobin / $ADMIN_PASS"
else
  ADMIN_LINE="skipped (users already exist)"
fi

log "Running production checks"
sudo -u "$APP_USER" bash -c "cd '$BACKEND' && ./venv/bin/python manage.py check --deploy" || warn "check --deploy reported warnings (review above)"

log "Installing systemd units"
install -m 644 "$APP_DIR/deploy/systemd/"*.service /etc/systemd/system/
install -m 644 "$APP_DIR/deploy/systemd/"*.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now tamir.service tamir-automation.timer tamir-digest.timer
systemctl restart tamir.service
sleep 2
systemctl is-active --quiet tamir.service || {
  journalctl -u tamir.service -n 60 --no-pager || true
  die "tamir.service failed to start"
}

log "Configuring nginx + TLS for $DOMAIN"
mkdir -p /var/www/certbot
cat > /etc/nginx/sites-available/tamir.conf <<EOF
server {
    listen 80;
    listen [::]:80;
    server_name $DOMAIN;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { try_files \$uri /index.html; }
}
EOF
ln -sf /etc/nginx/sites-available/tamir.conf /etc/nginx/sites-enabled/tamir.conf
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

if [[ ! -d "/etc/letsencrypt/live/$DOMAIN" ]]; then
  certbot --nginx -d "$DOMAIN" --redirect --non-interactive --agree-tos -m "$EMAIL"
fi

sed "s/__DOMAIN__/$DOMAIN/g" "$APP_DIR/deploy/nginx/tamir.conf" > /etc/nginx/sites-available/tamir.conf
nginx -t
systemctl reload nginx
certbot renew --dry-run || warn "certbot renewal dry-run failed; check DNS/port 80"

if command -v ufw >/dev/null; then
  ufw allow OpenSSH >/dev/null 2>&1 || true
  ufw allow "Nginx Full" >/dev/null 2>&1 || true
  warn "UFW rules prepared but NOT enabled automatically (avoid SSH lockout). Enable with: ufw enable"
fi

log "DONE"
cat <<EOF

  Site:    https://$DOMAIN
  Health:  https://$DOMAIN/api/v1/health/
  Admin:   https://$DOMAIN/admin/     ($ADMIN_LINE)

  Logs:    journalctl -u tamir.service -f
  Update:  re-upload changed files + frontend/dist, then:
           cd $BACKEND && ./venv/bin/pip install -r requirements.txt \\
             && ./venv/bin/python manage.py migrate \\
             && ./venv/bin/python manage.py collectstatic --noinput \\
             && systemctl restart tamir.service

  IMPORTANT: change the root password that was shared in chat and use SSH keys.
EOF
