.PHONY: help install dev test lint format clean check-env docker-build docker-up docker-down docker-logs

# Default target
help:
	@echo "Available targets:"
	@echo "  install     Install dependencies"
	@echo "  dev         Start development server"
	@echo "  test        Run tests"
	@echo "  lint        Run linters"
	@echo "  format      Format code"
	@echo "  check-env   Check development environment"
	@echo "  clean       Clean up temporary files"
	@echo "  docker-build  Build Docker images"
	@echo "  docker-up    Start Docker containers"
	@echo "  docker-down  Stop Docker containers"
	@echo "  docker-logs  Show Docker container logs"

# Install dependencies
install:
	@echo "Installing dependencies..."
	@if [ -f "pyproject.toml" ]; then \
		pip install poetry && poetry install; \
	else \
		pip install -r requirements.txt; \
	fi

# Start development server
dev:
	@echo "Starting development server..."
	@uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
test:
	@echo "Running tests..."
	@pytest tests/ -v

# Run linters
lint:
	@echo "Running linters..."
	@black --check --diff app/ tests/ scripts/
	@isort --check-only --diff app/ tests/ scripts/
	@flake8 app/ tests/ scripts/
	@mypy app/ tests/ scripts/

# Format code
format:
	@echo "Formatting code..."
	@black app/ tests/ scripts/
	@isort app/ tests/ scripts/

# Check development environment
check-env:
	@echo "Checking development environment..."
	@python scripts/check_environment.py

# Clean up temporary files
clean:
	@echo "Cleaning up..."
	@find . -type d -name "__pycache__" -exec rm -r {} +
	@find . -type d -name ".pytest_cache" -exec rm -r {} +
	@find . -type d -name ".mypy_cache" -exec rm -r {} +
	@find . -type f -name "*.py[co]" -delete
	@find . -type f -name "*.so" -delete
	@find . -type f -name "*.c" -delete
	@rm -rf .coverage htmlcov/ .pytest_cache/ build/ dist/ *.egg-info/

# Docker commands
docker-build:
	@echo "Building Docker images..."
	@docker-compose build

docker-up:
	@echo "Starting Docker containers..."
	@docker-compose up -d

docker-down:
	@echo "Stopping Docker containers..."
	@docker-compose down

docker-logs:
	@docker-compose logs -f

# Database commands
db-init:
	@echo "Initializing database..."
	@python -c "from app.db import init_db; init_db()"

db-upgrade:
	@echo "Running database migrations..."
	@alembic upgrade head

db-downgrade:
	@echo "Reverting database migrations..."
	@alembic downgrade -1

db-revision:
	@echo "Creating new database revision..."
	@alembic revision --autogenerate -m "$(m)"

# Documentation
docs-serve:
	@echo "Starting documentation server..."
	@mkdocs serve

docs-build:
	@echo "Building documentation..."
	@mkdocs build

# Utility commands
shell:
	@echo "Starting Python shell..."
	@python -m IPython --no-banner --no-confirm-exit

notebook:
	@echo "Starting Jupyter notebook..."
	@jupyter notebook

# Helpers
.env:
	@if [ ! -f ".env" ]; then \
		echo "Creating .env file from .env.example..."; \
		cp .env.example .env; \
		echo "Please update the .env file with your API keys"; \
	fi

# Auto-detect virtual environment
ACTIVATE_CMD = $(shell \
	if [ -f "venv/bin/activate" ]; then \
		echo ". venv/bin/activate && "; \
	elif [ -f ".venv/bin/activate" ]; then \
		echo ". .venv/bin/activate && "; \
	else \
		echo ""; \
	fi \
)

# Run with virtual environment activated
%: .env
	@$(ACTIVATE_CMD) $(MAKE) $@

# Default target
.DEFAULT_GOAL := help
