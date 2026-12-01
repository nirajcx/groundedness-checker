PYTHON ?= python3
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
