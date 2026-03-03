PYTHON?=python

setup:
	$(PYTHON) -m venv .venv
	. .venv/bin/activate && pip install -e ".[dev]"

lint:
	. .venv/bin/activate && ruff check .

test:
	. .venv/bin/activate && pytest

run:
	. .venv/bin/activate && energy-ops run-all

export-report:
	. .venv/bin/activate && energy-ops export-report

build-marts:
	. .venv/bin/activate && energy-ops build-marts
