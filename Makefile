PYTHON ?= python3
API_PORT ?= 8000
VENV := .venv/bin/python

.PHONY: dev test demo
dev:
	$(PYTHON) -m venv .venv
	$(VENV) -m pip install -e '.[dev]'

test:
	$(VENV) -m pytest -q

demo:
	@set -e; for fixture in examples/*.json; do \
		echo "$$fixture"; PYTHONPATH=backend $(PYTHON) -m groundcheck.cli --example "$$fixture"; \
	done

.PHONY: install backend frontend test-api start
install:
	$(PYTHON) -m venv .venv
	$(VENV) -m pip install -e '.[dev,api,api-test]'
	npm --prefix frontend ci

backend:
	$(VENV) -m uvicorn groundcheck.api:app --host 127.0.0.1 --port $(API_PORT)

start:
	$(MAKE) -j2 backend frontend

frontend:
	NEXT_PUBLIC_API_BASE_URL="$${NEXT_PUBLIC_API_BASE_URL:-http://127.0.0.1:$(API_PORT)}" npm --prefix frontend run dev

test-api:
	$(VENV) -m pytest -q backend/api_tests
