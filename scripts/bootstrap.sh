#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f .env ]]; then
  if ! grep -q GENERATE_WITH_BOOTSTRAP .env; then
    echo '.env already exists; keeping its values.'
    exit 0
  fi
  echo 'Replace GENERATE_WITH_BOOTSTRAP in the existing .env, or remove that unused example copy and run this script again.' >&2
  exit 1
fi
command -v openssl >/dev/null || { echo 'openssl is required to generate local passwords.' >&2; exit 1; }
umask 077
pg_password="$(openssl rand -hex 24)"
grafana_password="$(openssl rand -hex 24)"
sed -e "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=${pg_password}/" -e "s/^GRAFANA_ADMIN_PASSWORD=.*/GRAFANA_ADMIN_PASSWORD=${grafana_password}/" .env.example > .env
echo 'Created .env with fresh local passwords. Keep this file out of Git.'
