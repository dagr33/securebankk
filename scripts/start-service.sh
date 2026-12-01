
#!/usr/bin/env bash

set -euo pipefail

CONTEXT="securebank"

echo "Starting SecureBank infrastructure..."

minikube start -p "$CONTEXT"
kubectl config use-context "$CONTEXT"

echo "Checking SecureBank..."
kubectl -n securebank-lab-dev rollout status \
  deployment/securebank-lab-web --timeout=180s

echo "Checking Grafana..."
kubectl -n monitoring rollout status \
  deployment/monitoring-grafana --timeout=180s

forward() {
    local namespace="$1"
    local service="$2"
    local port="$3"

    while true; do
        kubectl --context "$CONTEXT" \
          -n "$namespace" port-forward \
          "svc/$service" "$port:80" || true

        echo "Reconnecting $service in 5 seconds..."
        sleep 5
    done
}

forward securebank-lab-dev securebank-lab-web 8088 &
WEB_PID=$!

forward monitoring monitoring-grafana 3000 &
GRAFANA_PID=$!

cleanup() {
    pkill -TERM -P "$WEB_PID" 2>/dev/null || true
    pkill -TERM -P "$GRAFANA_PID" 2>/dev/null || true
    kill "$WEB_PID" "$GRAFANA_PID" 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 0' INT TERM

sleep 5

echo ""
echo "===================================="
echo "SecureBank: http://localhost:8088"
echo "Grafana:    http://localhost:3000"
echo "===================================="
echo "Press Ctrl+C to stop port-forwarding."

open http://localhost:8088
open http://localhost:3000

wait

