PYTHON?=python

setup:
	$(PYTHON) -m venv .venv
	. .venv/bin/activate && pip install -e ".[dev]"

db-up:
	docker compose up -d db

db-down:
	docker compose down

db-reset:
	docker compose down -v
	docker compose up -d db

doctor:
	. .venv/bin/activate && python -m energy_ops_control_tower.doctor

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

visualize:
	. .venv/bin/activate && energy-ops visualize
