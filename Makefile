# =============================================================================
# Content Cannon — Project Makefile
# =============================================================================

SHELL := /bin/bash
.DEFAULT_GOAL := all

SERVICE_DIR := services/content-cannon
VENV := $(SERVICE_DIR)/.venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

# ---------------------------------------------------------------------------
# Targets
# ---------------------------------------------------------------------------

.PHONY: all install test lint typecheck format build docker-build docker-run clean

## all: Run the full quality pipeline
all: lint typecheck test build

## install: Create venv and install all dependencies
install:
	python3.12 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e "$(SERVICE_DIR)[dev]"
	$(VENV)/bin/playwright install chromium --with-deps

## test: Run all tests with coverage
test:
	cd $(SERVICE_DIR) && \
	$(CURDIR)/$(VENV)/bin/pytest \
		--cov=content_cannon \
		--cov-report=term-missing \
		-v

## lint: Run ruff linter
lint:
	cd $(SERVICE_DIR) && \
	$(CURDIR)/$(VENV)/bin/ruff check src/ tests/

## typecheck: Run mypy type checker
typecheck:
	cd $(SERVICE_DIR) && \
	$(CURDIR)/$(VENV)/bin/mypy src/content_cannon/

## format: Auto-format code with ruff
format:
	cd $(SERVICE_DIR) && \
	$(CURDIR)/$(VENV)/bin/ruff format src/ tests/

## build: Build the wheel with hatch
build:
	cd $(SERVICE_DIR) && \
	$(CURDIR)/$(VENV)/bin/hatch build

## docker-build: Build the Docker image
docker-build:
	docker build -t content-cannon:latest $(SERVICE_DIR)

## docker-run: Start services with docker-compose
docker-run:
	docker compose up

## clean: Remove build artifacts, caches, and venv
clean:
	rm -rf $(VENV)
	rm -rf $(SERVICE_DIR)/dist
	rm -rf $(SERVICE_DIR)/build
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf $(SERVICE_DIR)/htmlcov $(SERVICE_DIR)/coverage.xml $(SERVICE_DIR)/.coverage
	rm -rf $(SERVICE_DIR)/.mypy_cache $(SERVICE_DIR)/.ruff_cache $(SERVICE_DIR)/.pytest_cache
