#!/usr/bin/env bash
set -euo pipefail
base_url="${1:-http://localhost:8088}"
curl --fail --silent --show-error "$base_url/healthz"
echo
curl --fail --silent --show-error "$base_url/readyz"
echo
curl --fail --silent --show-error "$base_url/" >/dev/null
echo 'Smoke checks passed.'
