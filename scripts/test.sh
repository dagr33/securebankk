#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/bootstrap.sh
docker compose up -d --wait db
docker compose exec -T db sh -c 'if [ -z "$(psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT 1 FROM pg_database WHERE datname='"'"'securebank_test'"'"'")" ]; then createdb -U "$POSTGRES_USER" securebank_test; fi'
docker compose -f compose.yaml -f compose.test.yaml run --build --rm test
