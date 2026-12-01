.PHONY: init up down logs status smoke test frontend monitoring backup k8s
init:
	./scripts/bootstrap.sh
up:
	./scripts/dev.sh
down:
	docker compose down
logs:
	docker compose logs -f api
status:
	docker compose ps
smoke:
	./scripts/smoke.sh
test:
	./scripts/test.sh
frontend:
	cd frontend && npm ci && npm run build
monitoring:
	docker compose --profile observability up -d
backup:
	./scripts/backup.sh
k8s:
	./scripts/k8s-dev.sh
