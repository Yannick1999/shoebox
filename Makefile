.PHONY: help install dev dev-backend dev-frontend test test-backend test-frontend lint format build clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install:  ## Install backend + frontend deps
	cd backend && uv sync
	cd frontend && npm install

dev:  ## Run backend + frontend together (Ctrl-C stops both)
	@echo "→ backend: http://localhost:8000  ·  frontend: http://localhost:5173"
	@trap 'kill 0' INT TERM EXIT; \
		(cd backend && uv run uvicorn shoebox.main:app --reload --port 8000) & \
		(cd frontend && npm run dev) & \
		wait

dev-backend:  ## Run backend only
	cd backend && uv run uvicorn shoebox.main:app --reload --port 8000

dev-frontend:  ## Run frontend only
	cd frontend && npm run dev

test:  ## Run backend + frontend tests
	$(MAKE) test-backend
	$(MAKE) test-frontend

test-backend:  ## Run backend tests (pytest, ~3 min — Tesseract OCR is slow)
	cd backend && uv run pytest

test-frontend:  ## Run frontend tests (vitest, fast)
	cd frontend && npm test

lint:  ## Lint backend
	cd backend && uv run ruff check src tests

format:  ## Format backend
	cd backend && uv run ruff format src tests
	cd backend && uv run ruff check src tests --fix

build:  ## Build frontend for production
	cd frontend && npm run build

clean:  ## Remove build artifacts
	rm -rf backend/.venv backend/.pytest_cache backend/.ruff_cache backend/**/__pycache__
	rm -rf frontend/dist frontend/node_modules
