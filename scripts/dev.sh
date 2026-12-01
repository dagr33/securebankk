#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/bootstrap.sh
command -v docker >/dev/null || { echo 'Install and start Docker Desktop first.' >&2; exit 1; }
docker info >/dev/null 2>&1 || { echo 'Start Docker Desktop, then run this script again.' >&2; exit 1; }
docker compose up -d --build --wait --wait-timeout 180
web_port="$(sed -n 's/^WEB_PORT=//p' .env)"
echo "Open http://localhost:${web_port:-8088} and create your first account."
echo 'Logs: docker compose logs -f api'
