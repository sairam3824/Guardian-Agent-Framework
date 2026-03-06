SHELL := /bin/bash
PYTHON ?= python3
PIP := $(PYTHON) -m pip

.DEFAULT_GOAL := help

.PHONY: help venv setup setup-all setup-dev test lint typecheck build check-package ci-local \
		run-basic run-config run-auth run-prom run-dashboard docker-up docker-down docker-logs clean

help:
	@echo "Guardian Agent Make targets"
	@echo "  make venv           - Create local .venv"
	@echo "  make setup          - Install package (editable)"
	@echo "  make setup-all      - Install package with all extras"
	@echo "  make setup-dev      - Install package with dev extras"
	@echo "  make test           - Run pytest"
	@echo "  make lint           - Run ruff"
	@echo "  make typecheck      - Run mypy"
	@echo "  make build          - Build wheel/sdist"
	@echo "  make check-package  - Validate dist artifacts with twine"
	@echo "  make ci-local       - Run lint + typecheck + tests + build + package check"
	@echo "  make run-basic      - Run basic usage example"
	@echo "  make run-config     - Run config-loader example"
	@echo "  make run-auth       - Run escalation auth example"
	@echo "  make run-prom       - Run prometheus example app"
	@echo "  make run-dashboard  - Run Streamlit dashboard"
	@echo "  make docker-up      - Start docker-compose stack"
	@echo "  make docker-down    - Stop docker-compose stack"
	@echo "  make docker-logs    - Tail docker-compose logs"
	@echo "  make clean          - Remove local build/test caches"

venv:
	$(PYTHON) -m venv .venv

setup:
	$(PIP) install -e .

setup-all:
	$(PIP) install -e .[all]

setup-dev:
	$(PIP) install -e .[dev]

test:
	pytest

lint:
	ruff check src tests

typecheck:
	mypy src/guardian_agent

build:
	$(PYTHON) -m build

check-package:
	twine check dist/*

ci-local: lint typecheck test build check-package

run-basic:
	PYTHONPATH=src $(PYTHON) examples/basic_usage.py

run-config:
	PYTHONPATH=src $(PYTHON) examples/with_config_loader.py

run-auth:
	PYTHONPATH=src $(PYTHON) examples/with_escalation_auth.py

run-prom:
	GUARDIAN_AUDIT_PATH=./guardian_audit.jsonl GUARDIAN_METRICS_HOST=0.0.0.0 GUARDIAN_METRICS_PORT=9464 PYTHONPATH=src $(PYTHON) examples/with_prometheus.py

run-dashboard:
	GUARDIAN_AUDIT_PATH=./guardian_audit.jsonl streamlit run dashboard/app.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache build dist src/*.egg-info
