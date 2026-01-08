# Makefile for HubSpot Lead Intake Agent

.PHONY: help install run test clean lint format

help:  ## Show this help message
	@echo "HubSpot Lead Intake Agent - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies
	pip install -r requirements.txt

run:  ## Run the service in development mode
	python src/main.py

test:  ## Run tests
	pytest tests/ -v --cov=src

clean:  ## Clean up generated files
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf data/vector_store/

lint:  ## Run linters
	ruff check src/ tests/
	mypy src/

format:  ## Format code
	black src/ tests/
	ruff check --fix src/ tests/

setup:  ## Initial setup (create .env from example)
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "Created .env file from template"; \
		echo "Please edit .env and add your ANTHROPIC_API_KEY"; \
	else \
		echo ".env file already exists"; \
	fi

rebuild-index:  ## Rebuild the vector search index
	curl -X POST http://localhost:8000/api/v1/rebuild-index

health:  ## Check service health
	curl http://localhost:8000/api/v1/health

demo:  ## Run a demo lead through the system
	curl -X POST "http://localhost:8000/api/v1/intake" \
		-H "Content-Type: application/json" \
		-d '{"name":"Demo User","email":"demo@example.com","company":"Demo Corp","message":"We need HubSpot implementation for our sales team. Budget is $$50k, timeline is 2 months.","phone":"+1-555-0100"}'
