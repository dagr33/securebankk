#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/bootstrap.sh
profile="${SB_PROFILE:-securebank}"
namespace="${SB_NAMESPACE:-securebank-lab-dev}"
release="${SB_RELEASE:-securebank-lab}"
for tool in docker minikube kubectl helm; do command -v "$tool" >/dev/null || { echo "Missing command: $tool" >&2; exit 1; }; done
minikube start -p "$profile" --driver=docker
minikube -p "$profile" image build -t securebank-api:dev ./backend
minikube -p "$profile" image build -t securebank-web:dev ./frontend
kubectl --context "$profile" create namespace "$namespace" --dry-run=client -o yaml | kubectl --context "$profile" apply -f -
kubectl --context "$profile" -n "$namespace" create secret generic securebank-db --from-env-file=.env --dry-run=client -o yaml | kubectl --context "$profile" -n "$namespace" apply -f -
helm upgrade --install "$release" ./charts/securebank --kube-context "$profile" --namespace "$namespace" --set-string "api.rolloutToken=$(date +%s)" --wait --timeout 5m --history-max 5
printf 'Open a separate terminal and run:\nkubectl --context %s -n %s port-forward svc/%s-web 8088:80\nThen open http://localhost:8088\n' "$profile" "$namespace" "$release"
