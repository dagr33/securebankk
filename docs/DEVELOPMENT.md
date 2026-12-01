# Development without building a container on every edit

Use Python 3.12+, Node.js 22.13+ and a local PostgreSQL 16 server. The easiest DB
for this project remains the Compose `db` service, which is intentionally not
published to the host by default. If you want to connect local tools, create a
local Compose override mapping `127.0.0.1:5432:5432` for `db`, then use the generated
credentials in `.env`.

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
```

Set `DATABASE_URL` in the terminal to your own PostgreSQL DSN. It is a runtime
environment variable; Python does not automatically read the root `.env`.

```bash
cd backend
../.venv/bin/python -m app.migrate
../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Vite proxies `/api`, `/healthz` and `/readyz` to
`127.0.0.1:8000`, preserving a single browser origin.

## Checks

```bash
cd backend
../.venv/bin/ruff check app tests
../.venv/bin/python -m pytest -q
```

Without `TEST_DATABASE_URL`, the unit tests run and PostgreSQL integration tests
are explicitly skipped. To run the full suite, use `./scripts/test.sh`, or set
`TEST_DATABASE_URL` to a dedicated database whose name ends in `_test`. Tests run
migrations there and create synthetic records; never point them at app data.

Frontend build:

```bash
cd frontend
npm ci
npm run build
```

## Database changes

Append a new numbered SQL migration under `backend/migrations/`. Applied files
are immutable and checksummed. Run `python -m app.migrate` before starting a new
application version. The migrator uses a PostgreSQL advisory lock and one
transaction. Compose runs a one-shot migration service; Helm runs the migrator
in each API pod's init container with that same lock.

Useful references:

- https://fastapi.tiangolo.com/deployment/docker/
- https://www.postgresql.org/docs/16/explicit-locking.html
- https://www.psycopg.org/psycopg3/docs/advanced/pool.html
