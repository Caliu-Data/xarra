.PHONY: help build up down shell init query info clean

help:
	@echo "Xarra - SAP Business One Semantic Layer"
	@echo ""
	@echo "Usage:"
	@echo "  make build    - Build Docker image"
	@echo "  make up       - Start container"
	@echo "  make shell    - Open shell in container"
	@echo "  make init     - Initialize with sample data"
	@echo "  make query    - Run example query"
	@echo "  make info     - Show system info"
	@echo "  make clean    - Clean up data and generated files"
	@echo "  make down     - Stop and remove containers"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

shell:
	docker-compose run --rm xarra /bin/bash

init:
	docker-compose run --rm xarra xarra init

query:
	docker-compose run --rm xarra xarra sapb1 "Show total revenue from all invoices" --execute

info:
	docker-compose run --rm xarra xarra info

clean:
	rm -rf data/ ontology/data_contracts/ ontology/*.ttl dbt_project/target/ dbt_project/logs/
	@echo "✓ Cleaned data and generated files"

# Development commands (without Docker)
dev-install:
	curl -LsSf https://astral.sh/uv/install.sh | sh
	uv pip install -e ".[dev]"

dev-init:
	xarra init

dev-query:
	xarra sapb1 "Show total revenue from all invoices" --execute

dev-test:
	pytest tests/ -v

dev-format:
	black src/ tests/
	ruff check --fix src/ tests/
