# SecureBank — DevOps Learning Project

A standalone, self-contained banking web application built with **React + FastAPI + PostgreSQL**.
It runs on your Mac with Docker or in your Kubernetes cluster.
All balances, cards, and payments are simulated.

## 1. First Start on Your Mac

First, open **Docker Desktop**. After opening the ZIP file, enter the project folder in Terminal:

```bash
cd ~/Downloads/securebank-devops
chmod +x scripts/*.sh
./scripts/dev.sh
```

The script creates `.env` with randomized local passwords, builds the images,
starts PostgreSQL, runs the migrations, and starts the backend and frontend.

Open **http://localhost:8088** and register with your email address and password.
Your password must contain at least 10 characters. A customer ID is generated automatically.

The first build requires internet access and may take several minutes.

```bash
docker compose ps
./scripts/smoke.sh
docker compose logs -f api
```

Press `Ctrl+C` to stop viewing logs. The containers continue running.

## 2. Features

- Standard registration and sign-in with email and password.
- A unique `SB-...` customer ID.
- AMD, USD, and EUR accounts, plus the ability to open new accounts.
- Transfers by customer ID, between your own accounts, or to a savings goal.
- Currency exchange with clearly displayed demo exchange rates.
- Transaction confirmation, history, search, filters, and CSV export.
- Demo card freezing and daily spending limit controls.
- Savings goals, demo top-ups, and utility payments.
- Spending analytics, Armenian/English interface, and a mobile-friendly layout.

When you register, you receive demo starting balances. Transfers update
both accounts inside a single PostgreSQL transaction. Balances are stored
as integer minor currency units. Duplicate request IDs do not create a
second transfer, and balances cannot become negative.

### Try It with Two Demo Users

1. Register the first user in a normal browser window.
2. Open an Incognito window and register the second user with another email address.
3. Copy the customer ID from the second user's **Settings** page.
4. On the first user's **Transfers** page, send 1,000 AMD, for example.
5. Refresh the second user's page and verify the incoming transfer and balance.

You can also use the demo recipients `SB-DEMO-0001`, `SB-DEMO-0002`, and `SB-DEMO-0003`.

## 3. Services

| Component | Technology | Purpose |
|---|---|---|
| `frontend/` | React, TypeScript, Vite, Nginx | Interface and `/api` reverse proxy |
| `backend/` | Python, FastAPI, psycopg | Authentication, accounts, transfers, and API |
| PostgreSQL | PostgreSQL 16 | Customers, sessions, and accounting records |
| `charts/securebank/` | Helm | Deployments, StatefulSet, PVC, probes, and RBAC |
| `monitoring/` | Prometheus, Grafana | Metrics, dashboards, and alert rules |
| GitHub Actions | CI | Tests, builds, Trivy, and GHCR images |
| `gitops/` | Argo CD example | Staging deployment from Git |

Only the frontend port is exposed on the local machine. The backend and database
are available through Compose's internal network. The default port is 8088 to
reduce conflicts with other applications. To change it, edit `WEB_PORT` in `.env`.

## 4. Essential Commands

```bash
# Rebuild and start
./scripts/dev.sh

# Check status
docker compose ps

# View logs
docker compose logs -f api web

# Check health/readiness
./scripts/smoke.sh

# Run backend tests with the separate securebank_test database
./scripts/test.sh

# Create a backup
./scripts/backup.sh

# Stop while preserving the database volume
docker compose down
```

Passwords are stored in `.env`. This file and backups are excluded from Git.
API documentation: **http://localhost:8088/api/docs**.

## 5. Minikube: Step by Step

By default, the script uses the **securebank** profile and the separate
**securebank-lab-dev** namespace. The Helm release is named **securebank-lab**.

```bash
./scripts/k8s-dev.sh
```

This builds the images in Minikube, creates the namespace and Secret, and deploys
the application with Helm. The database uses a PVC. Migrations run in an init
container in the API pod, and a PostgreSQL advisory lock prevents concurrent migrations.

In a separate terminal:

```bash
kubectl --context securebank -n securebank-lab-dev port-forward svc/securebank-lab-web 8088:80
```

Open **http://localhost:8088**. If Compose is already using the same port,
run `docker compose down` in that project folder first.

```bash
kubectl --context securebank -n securebank-lab-dev get pods,svc,pvc
kubectl --context securebank -n securebank-lab-dev logs deployment/securebank-lab-api
kubectl --context securebank -n securebank-lab-dev get events --sort-by=.lastTimestamp
helm --kube-context securebank -n securebank-lab-dev history securebank-lab
```

To select another profile or namespace:

```bash
SB_PROFILE=securebank SB_NAMESPACE=my-bank-dev ./scripts/k8s-dev.sh
```

Compose and Kubernetes use separate databases, and users are created in the
selected environment.

## 6. Recommended DevOps Learning Path

Open **[docs/LEARNING-HY.md](docs/LEARNING-HY.md)** for practical exercises covering
Git, Docker, Compose, CI, GHCR, Kubernetes, Helm, RBAC, NetworkPolicy, monitoring,
HPA, Argo CD, backups, and rollbacks.

The incident exercises are in **[docs/RUNBOOK-HY.md](docs/RUNBOOK-HY.md)**.
The CI/CD setup is documented in **[docs/CI-CD.md](docs/CI-CD.md)**.
For local development without containers, see **[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)**.

## 7. Important Notes

- `/healthz` checks the API process, while `/readyz` checks database readiness.
- For local HTTP, `COOKIE_SECURE=false`. In a TLS-enabled environment, it
  should be `true`, and `ALLOWED_ORIGINS` should contain your real HTTPS address.
- Card freeze/limit settings are simulated and stored in the database.
  Utility payments are deducted from the account's demo balance.
- GitHub Actions will run after you push the project to your repository.
  Argo CD repository, registry, and domain values should be updated for your environment.
- This application is designed for learning and is not connected to a real bank
  or payment network.
