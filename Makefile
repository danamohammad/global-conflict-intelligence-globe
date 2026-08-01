.DEFAULT_GOAL := help
SHELL := /bin/sh
COMPOSE := docker compose

.PHONY: help setup secrets up down restart logs ps build migrate seed \
        collect process test test-backend test-frontend lint shell-api shell-db \
        backup restore-check clean

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

setup: ## Create .env from the template with freshly generated secrets
	@if [ -f .env ]; then \
		echo ".env already exists; refusing to overwrite it."; exit 1; \
	fi
	@cp .env.example .env
	@$(MAKE) --no-print-directory secrets
	@echo "Created .env. Review it, then run: make up"

secrets: ## Generate strong local secrets into the existing .env
	@if [ ! -f .env ]; then echo "No .env found. Run: make setup"; exit 1; fi
	@JWT=$$(openssl rand -hex 32); \
	 PG=$$(openssl rand -hex 16); \
	 GF=$$(openssl rand -hex 16); \
	 sed -i.bak \
	   -e "s|^JWT_SECRET=.*|JWT_SECRET=$$JWT|" \
	   -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$$PG|" \
	   -e "s|^GRAFANA_PASSWORD=.*|GRAFANA_PASSWORD=$$GF|" \
	   -e "s|^DATABASE_URL=.*|DATABASE_URL=postgresql+psycopg://gcig:$$PG@postgres:5432/gcig|" \
	   .env && rm -f .env.bak
	@echo "Secrets written to .env (values not printed here by design)."

up: ## Build and start the default stack
	$(COMPOSE) up --build -d
	@echo ""
	@echo "  Public globe:    http://localhost:$${WEB_PORT:-3000}"
	@echo "  Admin dashboard: http://localhost:$${ADMIN_PORT:-3001}"
	@echo "  API docs:        http://localhost:$${API_PORT:-8000}/docs"
	@echo "  Health:          http://localhost:$${API_PORT:-8000}/api/v1/system/health"

down: ## Stop the stack (volumes are preserved)
	$(COMPOSE) down

restart: ## Restart every service
	$(COMPOSE) restart

build: ## Rebuild images without starting
	$(COMPOSE) build

ps: ## Show container status
	$(COMPOSE) ps

logs: ## Follow logs from every service
	$(COMPOSE) logs -f

migrate: ## Apply database migrations and reseed reference data
	$(COMPOSE) run --rm migrate

collect: ## Run every enabled collector once, now
	$(COMPOSE) exec collector-worker python run.py once

process: ## Run the processing pipeline once, now
	$(COMPOSE) exec processing-worker python run.py once

test: test-backend ## Run the full test suite

test-backend: ## Run backend unit tests
	$(COMPOSE) run --rm --entrypoint sh migrate -c "cd /app && python -m pytest tests/unit -q"

test-integration: ## Run integration tests against the running stack
	$(COMPOSE) run --rm --entrypoint sh migrate -c "cd /app && python -m pytest tests/integration -q"

test-frontend: ## Run frontend tests
	cd apps/web && npm test --silent

lint: ## Lint and type-check the backend
	$(COMPOSE) run --rm --entrypoint sh migrate -c "cd /app && python -m compileall -q apps/api/app workers"

shell-api: ## Open a shell in the API container
	$(COMPOSE) exec api sh

shell-db: ## Open psql in the database container
	$(COMPOSE) exec postgres psql -U $${POSTGRES_USER:-gcig} -d $${POSTGRES_DB:-gcig}

backup: ## Write a compressed database backup to ./backups
	./scripts/backup.sh

restore-check: ## Verify the newest backup restores into a scratch database
	./scripts/restore-test.sh

clean: ## Stop the stack and DELETE all data volumes
	@printf "This deletes all stored events and the database. Type 'yes' to continue: "; \
	 read confirm; [ "$$confirm" = "yes" ] || { echo "Aborted."; exit 1; }
	$(COMPOSE) down -v
