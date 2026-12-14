#!/usr/bin/env bash
# ALSTAR backend — install or update on an Ubuntu server (22.04 / 24.04).
#
#   sudo bash deploy/setup.sh                 # first install and every update
#   sudo DOMAIN=api.alstar.uz bash deploy/setup.sh
#
# Safe to re-run: it pulls the code, installs dependencies, migrates, seeds
# (only what is missing), collects static files and restarts the service.
# Secrets are generated once into $APP_DIR/.env (mode 600) and never printed.
set -euo pipefail

# Run from a private copy: the "Code" step below rewrites this very file in the
# checkout, and bash reads a script while it runs.
if [[ -z "${ALSTAR_SETUP_COPY:-}" ]]; then
  copy="$(mktemp)"; cp "$0" "$copy"
  ALSTAR_SETUP_COPY=1 exec bash "$copy" "$@"
fi

REPO_URL="${REPO_URL:-https://github.com/xojimuhammedov/alstar-backend.git}"
BRANCH="${BRANCH:-main}"
APP_USER="${APP_USER:-alstar}"
APP_DIR="${APP_DIR:-/opt/alstar-backend}"
DATA_DIR="${DATA_DIR:-/srv/alstar}"          # uploaded media lives outside the checkout
DB_NAME="${DB_NAME:-alstar_db}"
DB_USER="${DB_USER:-alstar}"
DOMAIN="${DOMAIN:-api.alstar.uz}"
PUBLIC_IP="${PUBLIC_IP:-$(curl -fsS -4 --max-time 5 https://api.ipify.org || hostname -I | awk '{print $1}')}"

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
[[ $EUID -eq 0 ]] || { echo "Run with sudo." >&2; exit 1; }

log "System packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq git curl nginx postgresql postgresql-contrib >/dev/null

log "App user and folders"
id -u "$APP_USER" >/dev/null 2>&1 || useradd --system --create-home --home-dir "/home/$APP_USER" --shell /bin/bash "$APP_USER"
mkdir -p "$APP_DIR" "$DATA_DIR/media"
chown -R "$APP_USER:$APP_USER" "$APP_DIR" "$DATA_DIR"
as_app() { sudo -u "$APP_USER" -H bash -lc "$*"; }

log "uv (Python package manager)"
if ! as_app 'command -v uv >/dev/null || test -x ~/.local/bin/uv'; then
  as_app 'curl -LsSf https://astral.sh/uv/install.sh | sh' >/dev/null
fi
UV="/home/$APP_USER/.local/bin/uv"

log "Code ($BRANCH)"
if [[ -d "$APP_DIR/.git" ]]; then
  as_app "cd '$APP_DIR' && git fetch -q origin '$BRANCH' && git reset -q --hard 'origin/$BRANCH'"
else
  as_app "git clone -q --branch '$BRANCH' '$REPO_URL' '$APP_DIR'"
fi
as_app "cd '$APP_DIR' && git log --oneline -1"
# Continue with the script version that was just pulled.
if [[ -z "${ALSTAR_SETUP_FRESH:-}" ]]; then
  fresh="$(mktemp)"; cp "$APP_DIR/deploy/setup.sh" "$fresh"
  ALSTAR_SETUP_FRESH=1 exec bash "$fresh" "$@"
fi

log "PostgreSQL database"
if [[ ! -f "$APP_DIR/.env" ]]; then
  DB_PASSWORD="$(openssl rand -hex 24)"
  if sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='$DB_USER'" | grep -q 1; then
    sudo -u postgres psql -qc "ALTER ROLE $DB_USER WITH LOGIN PASSWORD '$DB_PASSWORD'"
  else
    sudo -u postgres psql -qc "CREATE ROLE $DB_USER WITH LOGIN PASSWORD '$DB_PASSWORD'"
  fi
  sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" | grep -q 1 \
    || sudo -u postgres createdb -O "$DB_USER" "$DB_NAME"

  log "Writing $APP_DIR/.env (secrets generated here, not printed)"
  umask 077
  cat >"$APP_DIR/.env" <<EOF
APP_ENV=production
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=$(openssl rand -base64 48 | tr -d '\n/+=')
DJANGO_ALLOWED_HOSTS=$DOMAIN,$PUBLIC_IP,localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=https://$DOMAIN,http://$DOMAIN,http://$PUBLIC_IP
LOG_LEVEL=INFO

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=$DB_USER
POSTGRES_PASSWORD=$DB_PASSWORD
POSTGRES_DB=$DB_NAME

ADMIN_USERNAME=admin
ADMIN_PASSWORD=$(openssl rand -base64 18 | tr -d '\n/+=')
ADMIN_EMAIL=info@alstar.uz

CORS_ALLOW_ALL_ORIGINS=false
CORS_ALLOWED_ORIGINS=https://alstar.uz,https://www.alstar.uz,https://xojimuhammedov.github.io,http://localhost:5173
FRONTEND_URL=https://alstar.uz

NUM_PROXIES=1
MEDIA_ROOT=$DATA_DIR/media

# Plain HTTP until the domain has a certificate (deploy/README.md → HTTPS).
SESSION_COOKIE_SECURE=false
CSRF_COOKIE_SECURE=false
SECURE_SSL_REDIRECT=false
SECURE_HSTS_SECONDS=0
EOF
  chown "$APP_USER:$APP_USER" "$APP_DIR/.env"
  chmod 600 "$APP_DIR/.env"
fi

log "Dependencies, migrations, seed, static files"
as_app "cd '$APP_DIR' && '$UV' sync --frozen --no-dev -q"
as_app "cd '$APP_DIR' && '$UV' run --no-dev python manage.py migrate --noinput"
as_app "cd '$APP_DIR' && '$UV' run --no-dev python manage.py seed_alstar"
as_app "cd '$APP_DIR' && '$UV' run --no-dev python manage.py collectstatic --noinput -v0"
as_app "cd '$APP_DIR' && '$UV' run --no-dev python manage.py check --deploy --fail-level ERROR"

log "systemd service"
sed -e "s|@APP_USER@|$APP_USER|g" -e "s|@APP_DIR@|$APP_DIR|g" \
  "$APP_DIR/deploy/alstar-backend.service" >/etc/systemd/system/alstar-backend.service
systemctl daemon-reload
systemctl enable -q alstar-backend
systemctl restart alstar-backend

log "nginx"
# Written only on the first install: certbot adds HTTPS to this file later,
# and re-running the script must not take it away.
if [[ ! -f /etc/nginx/sites-available/alstar-backend ]]; then
  sed -e "s|@DOMAIN@|$DOMAIN|g" -e "s|@PUBLIC_IP@|$PUBLIC_IP|g" -e "s|@DATA_DIR@|$DATA_DIR|g" \
    "$APP_DIR/deploy/nginx.conf" >/etc/nginx/sites-available/alstar-backend
else
  echo "Keeping the existing /etc/nginx/sites-available/alstar-backend"
fi
ln -sf /etc/nginx/sites-available/alstar-backend /etc/nginx/sites-enabled/alstar-backend
# Other sites on the server are left alone; ours answers only to $DOMAIN and the IP.
nginx -t -q
systemctl reload nginx

log "Health check"
for _ in $(seq 1 20); do
  if curl -fsS -H "Host: $DOMAIN" http://127.0.0.1:8000/api/health/ >/dev/null; then
    echo "OK: gunicorn answers; site: https://$DOMAIN/api/health/"
    exit 0
  fi
  sleep 1
done
echo "Health check failed — see: journalctl -u alstar-backend -n 50" >&2
exit 1
