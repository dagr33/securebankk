# Validation performed for this package

- Frontend TypeScript check and Vite production build: passed.
- Backend Ruff checks: passed.
- Backend test suite: **27 passed**, including integration tests against a real
  temporary **PostgreSQL 16.2** instance. This covers registration, login/logout,
  customer isolation, ledger balances, transfers, overdrafts, duplicate request
  IDs, simultaneous opposite transfers, savings, exchange, bills, card ownership,
  CSRF checks, health, readiness and metrics.
- Helm **3.17.3** lint: passed.
- Default Helm render: 8 Kubernetes objects parsed successfully.
- Helm render with HPA, ingress, monitoring and network policies enabled:
  15 Kubernetes objects parsed successfully.
- Docker Compose 2.35.1: combined application/test configuration validated with `config --quiet`.
- Shell scripts, workflow YAML and monitoring configuration: parsed.

A Docker engine and a Kubernetes cluster were not available in the build
workspace. Container startup and a live cluster rollout must therefore be
verified on your machine with `./scripts/dev.sh`, `./scripts/test.sh` and
`./scripts/k8s-dev.sh`. GitHub Actions, GHCR publishing and Argo CD require your
own repository/cluster setup and have not been run on your accounts.

No personal account, real bank connection or real payment was created.
