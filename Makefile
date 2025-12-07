.PHONY: help setup build up down restart logs test clean health docs

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-15s %s\n", $$1, $$2}'

setup: ## Initial project setup
	@echo "Setting up project structure..."
	@mkdir -p models services database data
	@touch models/__init__.py services/__init__.py database/__init__.py
	@cp -n .env.example .env 2>/dev/null || true
	@chmod +x test_api.sh
	@echo "✓ Setup complete"

build: ## Build Docker image
	docker-compose build

up: ## Start the API
	docker-compose up -d
	@echo "✓ API starting..."
	@echo "  Swagger UI: http://localhost:8000/docs"
	@echo "  Health: http://localhost:8000/healthz"

down: ## Stop the API
	docker-compose down

restart: ## Restart the API
	docker-compose restart

logs: ## View logs (follow mode)
	docker-compose logs -f

test: ## Run API tests
	@./test_api.sh

clean: ## Remove containers and volumes
	docker-compose down -v
	rm -rf data/*.db

health: ## Check API health
	@curl -s http://localhost:8000/healthz | jq .

metrics: ## View API metrics
	@curl -s http://localhost:8000/metrics | jq .

docs: ## Open API documentation in browser
	@echo "Opening documentation..."
	@open http://localhost:8000/docs 2>/dev/null || xdg-open http://localhost:8000/docs 2>/dev/null || echo "Visit http://localhost:8000/docs"

dev: ## Run in development mode with auto-reload
	docker-compose up --build

fresh: clean build up ## Fresh start (clean + build + up)

install-local: ## Install dependencies locally (without Docker)
	pip install -r requirements.txt
	python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

run-local: ## Run locally without Docker
	uvicorn main:app --reload --host 0.0.0.0 --port 8000