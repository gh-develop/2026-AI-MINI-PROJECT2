PYTHON ?= python

.PHONY: test lint typecheck dataset-build dataset-validate dataset-list
test:
	$(PYTHON) -m pytest
	cd frontend && npm test
lint:
	$(PYTHON) -m ruff check backend/app backend/tests evaluation scripts
	cd frontend && npm run lint
typecheck:
	cd backend && $(PYTHON) -m mypy
	cd frontend && npm run typecheck
dataset-build:
	$(PYTHON) -m evaluation.cli build
dataset-validate:
	$(PYTHON) -m evaluation.cli validate
dataset-list:
	$(PYTHON) -m evaluation.cli list
