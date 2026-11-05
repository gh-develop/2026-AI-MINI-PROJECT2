PYTHON ?= python

.PHONY: test lint typecheck golden-validate golden-list eval eval-report
test:
	$(PYTHON) -m pytest
	cd frontend && npm test
lint:
	$(PYTHON) -m ruff check backend/app backend/tests evaluation scripts
	cd frontend && npm run lint
typecheck:
	cd backend && $(PYTHON) -m mypy
	cd frontend && npm run typecheck
golden-validate:
	$(PYTHON) -m evaluation.cli golden-validate
golden-list:
	$(PYTHON) -m evaluation.cli golden-list
eval:
	$(PYTHON) -m evaluation.cli run $(if $(TASK),--task $(TASK)) $(if $(SUITE),--suite $(SUITE)) --output evaluation/results/run.json
eval-report:
	$(PYTHON) -m evaluation.cli report --output evaluation/results/report.json
