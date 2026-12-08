#!/usr/bin/env bash
# Creates artificial failures to test alerting end to end.
#
#   ./scripts/chaos-test.sh pod        crash-looping pod in securebank-dev
#                                      -> Prometheus alert -> Alertmanager -> Telegram
#                                      -> ERROR logs visible in Grafana/Loki
#   ./scripts/chaos-test.sh status     show the test pod and firing alerts
#   ./scripts/chaos-test.sh clean      delete the test pod (alerts resolve)
#   ./scripts/chaos-test.sh telegram   send one test message straight to Telegram
#   ./scripts/chaos-test.sh ci         trigger a failing "SecureBank CI" run
#                                      -> notify-failure job -> Telegram
#
# Env: NAMESPACE (default securebank-dev), TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID
# (asked for if missing), GITHUB_TOKEN (optional, for "ci").
set -euo pipefail

NAMESPACE="${NAMESPACE:-securebank-dev}"
POD=chaos-crash
REPO="${REPO:-dagr33/securebankk}"
AM_POD=alertmanager-monitoring-kube-prometheus-alertmanager-0

usage() { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

pod() {
  echo "Creating crash-looping pod '$POD' in namespace $NAMESPACE..."
  kubectl -n "$NAMESPACE" apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: $POD
  labels: {app: chaos-test}
spec:
  restartPolicy: Always
  securityContext:
    runAsNonRoot: true
    runAsUser: 65534
    seccompProfile: {type: RuntimeDefault}
  containers:
    - name: crash
      image: busybox:1.37
      command: [sh, -c]
      args:
        - |
          echo "INFO chaos-test starting"
          for i in 1 2 3 4 5; do echo "ERROR chaos-test simulated failure #\$i"; sleep 2; done
          echo "FATAL chaos-test exiting with code 1"
          exit 1
      resources:
        requests: {cpu: 10m, memory: 16Mi}
        limits: {cpu: 50m, memory: 32Mi}
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities: {drop: [ALL]}
EOF
  cat <<EOF

Done. What to expect:
  ~1-3 min  Telegram (Alertmanager chat): SecureBankContainerRestarted, SecureBankPodNotReady
  now       Grafana -> Explore -> Loki:  {namespace="$NAMESPACE", pod="$POD"} |= "ERROR"
Check:      $0 status
Clean up:   $0 clean   (alerts then send RESOLVED)
EOF
}

status() {
  kubectl -n "$NAMESPACE" get pod "$POD" 2>/dev/null || echo "No test pod in $NAMESPACE."
  echo
  echo "Firing alerts in Alertmanager:"
  kubectl -n monitoring exec "$AM_POD" -c alertmanager -- \
    amtool alert query --alertmanager.url=http://localhost:9093 2>/dev/null \
    || echo "(could not reach Alertmanager)"
}

clean() {
  kubectl -n "$NAMESPACE" delete pod "$POD" --ignore-not-found --wait=false
  echo "Test pod deleted. Alerts resolve within a few minutes."
}

ask_telegram() {
  if [ -z "${TELEGRAM_BOT_TOKEN:-}" ]; then
    read -rsp "Telegram bot token: " TELEGRAM_BOT_TOKEN; echo
  fi
  if [ -z "${TELEGRAM_CHAT_ID:-}" ]; then
    read -rp "Telegram chat ID: " TELEGRAM_CHAT_ID
  fi
  TELEGRAM_BOT_TOKEN="${TELEGRAM_BOT_TOKEN//[[:space:]]/}"
}

telegram() {
  ask_telegram
  curl -sS --fail-with-body -o /dev/null \
    "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
    --data-urlencode "chat_id=${TELEGRAM_CHAT_ID}" \
    --data-urlencode "text=🧪 SecureBank chaos-test: Telegram notifications work ($(date '+%Y-%m-%d %H:%M'))"
  echo "Sent. Check the Telegram chat."
}

ci() {
  local url="https://github.com/$REPO/actions/workflows/ci.yaml"
  if [ -z "${GITHUB_TOKEN:-}" ]; then
    cat <<EOF
To trigger a failing CI run (needs ci.yaml with workflow_dispatch on main):
  1. Open $url
  2. Run workflow -> branch: main -> tick "simulate_failure" -> Run workflow
  3. In a few minutes "notify-failure" sends a message to the GitHub Actions Telegram chat.
Or set GITHUB_TOKEN (fine-grained, Actions: read & write) and rerun this command.
EOF
    return
  fi
  curl -sS --fail-with-body -X POST \
    -H "Authorization: Bearer $GITHUB_TOKEN" -H "Accept: application/vnd.github+json" \
    "https://api.github.com/repos/$REPO/actions/workflows/ci.yaml/dispatches" \
    -d '{"ref":"main","inputs":{"simulate_failure":"true"}}'
  echo "Triggered. Watch: $url"
}

case "${1:-}" in
  pod) pod ;;
  status) status ;;
  clean) clean ;;
  telegram) telegram ;;
  ci) ci ;;
  *) usage ;;
esac
