.PHONY: dev up down build logs health setup local backend frontend infra migrate stop-dev
.PHONY: check-docker check-docker-running help-docker infra-brew db-create-brew migrate-local dev-brew env-brew

# Default: Docker if healthy, else show help
dev:
	@if docker info >/dev/null 2>&1; then \
		$(MAKE) up; \
	else \
		$(MAKE) help-docker; \
		exit 1; \
	fi

check-docker:
	@command -v docker >/dev/null 2>&1 || ( \
		echo "Docker not installed."; \
		$(MAKE) help-docker; \
		exit 1)

check-docker-running: check-docker
	@docker info >/dev/null 2>&1 || ( \
		echo "Docker Desktop is installed but not running."; \
		$(MAKE) help-docker; \
		exit 1)

help-docker:
	@echo ""
	@echo "=== Docker not available ==="
	@echo ""
	@echo "If Docker Desktop won't start, try:"
	@echo "  1. Quit Docker fully (menu bar whale icon → Quit Docker Desktop)"
	@echo "  2. open -a Docker"
	@echo "  3. Wait 30–60s until the whale icon stops animating"
	@echo "  4. Still broken? Docker Desktop → Troubleshoot → Reset to factory defaults"
	@echo "  5. Last resort: brew reinstall --cask docker"
	@echo ""
	@echo "=== No-Docker alternative (Homebrew) ==="
	@echo ""
	@echo "  make infra-brew      # install + start Postgres 16 + Redis"
	@echo "  make migrate-local   # run Alembic migrations"
	@echo "  make dev-brew        # backend + frontend (no Docker)"
	@echo ""
	@echo "Update .env DATABASE_URL for Homebrew Postgres:"
	@echo "  DATABASE_URL=postgresql+asyncpg://$(USER)@localhost:5432/hesaidsshesaid"
	@echo ""

up: check-docker-running
	docker compose up --build

down: check-docker-running
	docker compose down

build: check-docker-running
	docker compose build

logs: check-docker-running
	docker compose logs -f

health:
	curl -sf http://localhost:8000/health | python3 -m json.tool

# --- Local app (no containers) ---

setup:
	@echo "Installing backend dependencies..."
	@cd backend && (test -d .venv || python3 -m venv .venv) && .venv/bin/pip install -q -e ".[dev]"
	@echo "Installing frontend dependencies..."
	@cd frontend && npm install
	@echo "Done."

backend:
	@cd backend && .venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

frontend:
	@cd frontend && npm run dev

local: setup stop-dev
	@echo "Starting backend (8000) and frontend (3000)..."
	@echo "Requires Postgres — run 'make infra-brew' first if not using Docker."
	@echo "Press Ctrl+C to stop both."
	@$(MAKE) -j2 backend frontend

dev-brew: setup env-brew migrate-local stop-dev
	@echo "Starting backend (http://localhost:8000) + frontend (http://localhost:3000)..."
	@echo "API docs: http://localhost:8000/docs"
	@echo "Press Ctrl+C to stop both."
	@$(MAKE) -j2 backend frontend

stop-dev:
	@echo "Freeing ports 8000, 3000, 3002..."
	@-lsof -tiTCP:8000 -sTCP:LISTEN | xargs kill 2>/dev/null || true
	@-lsof -tiTCP:3000 -sTCP:LISTEN | xargs kill 2>/dev/null || true
	@-lsof -tiTCP:3002 -sTCP:LISTEN | xargs kill 2>/dev/null || true
	@sleep 1
	@echo "Done."

# --- Homebrew infra (no Docker) ---

BREW_PG_BIN := $(shell brew --prefix postgresql@16 2>/dev/null)/bin
BREW_DATABASE_URL := postgresql+asyncpg://$(USER)@localhost:5432/hesaidsshesaid

env-brew:
	@if [ ! -f .env ]; then cp .env.example .env; fi
	@if grep -qE '^GEMINI_API_KEY=[[:space:]]*$$' .env; then \
		echo ""; \
		echo "WARNING: GEMINI_API_KEY is empty in .env"; \
		echo "  Get a key: https://aistudio.google.com/apikey"; \
		echo "  Then set:  GEMINI_API_KEY=...  in .env and restart the backend"; \
		echo ""; \
	fi
	@if grep -q 'postgresql+asyncpg://postgres:postgres@' .env; then \
		sed -i '' 's|postgresql+asyncpg://postgres:postgres@localhost:5432/hesaidsshesaid|$(BREW_DATABASE_URL)|' .env; \
		echo "Updated .env DATABASE_URL → $(BREW_DATABASE_URL)"; \
	fi

infra-brew: env-brew
	@command -v brew >/dev/null || (echo "Install Homebrew first: https://brew.sh"; exit 1)
	brew list postgresql@16 >/dev/null 2>&1 || brew install postgresql@16
	brew list redis >/dev/null 2>&1 || brew install redis
	brew services start postgresql@16
	brew services start redis
	@echo "Waiting for Postgres..."
	@sleep 3
	@$(MAKE) db-create-brew
	@echo ""
	@echo "Postgres + Redis running."
	@echo "DATABASE_URL=$(BREW_DATABASE_URL)"
	@echo ""
	@echo "Next: make migrate-local && make dev-brew"

db-create-brew:
	@if [ -x "$(BREW_PG_BIN)/createdb" ]; then \
		"$(BREW_PG_BIN)/createdb" hesaidsshesaid 2>/dev/null || true; \
		echo "Database 'hesaidsshesaid' ready (or already exists)."; \
	else \
		echo "PostgreSQL 16 not found. Run: brew install postgresql@16"; \
		exit 1; \
	fi

migrate-local: setup env-brew
	@cd backend && .venv/bin/alembic upgrade head

# --- Docker infra only ---

infra: check-docker-running
	docker compose up -d postgres redis

migrate: check-docker-running
	docker compose up -d postgres
	@echo "Waiting for Postgres..."
	@sleep 3
	cd backend && .venv/bin/alembic upgrade head

up-infra: check-docker-running
	docker compose up --build postgres redis backend frontend
