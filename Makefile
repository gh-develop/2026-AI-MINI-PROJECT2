PYTHON ?= python
MODE ?= C

.PHONY: test lint typecheck golden-validate golden-list eval eval-compare eval-report
test:
	$(PYTHON) -m pytest
	cd frontend && npm test
lint:
	$(PYTHON) -m ruff check backend/app backend/tests evaluation scripts/check_phase0.py
	cd frontend && npm run lint
typecheck:
	cd backend && $(PYTHON) -m mypy
	cd frontend && npm run typecheck
golden-validate:
	$(PYTHON) -m evaluation.cli golden-validate
golden-list:
	$(PYTHON) -m evaluation.cli golden-list
eval:
	$(PYTHON) -m evaluation.cli run --mode $(MODE) $(if $(TASK),--task $(TASK)) $(if $(SUITE),--suite $(SUITE)) --output evaluation/results/run.json
eval-compare:
	$(PYTHON) -m evaluation.cli compare --output evaluation/results/compare.json
eval-report:
	$(PYTHON) -m evaluation.cli report --output evaluation/results/report.json
