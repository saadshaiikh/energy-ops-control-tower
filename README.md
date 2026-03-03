# Energy Operations Control Tower

A portfolio-grade energy analytics and reporting platform that turns public EIA commodity data into weekly operational KPIs, anomaly insights, forecasts, and a stakeholder-ready Excel reporting pack. It is designed to feel like a real internal tool used by operations, analytics, and leadership teams.

**What This Project Proves**
- Data engineering: repeatable ETL into PostgreSQL with dimensional modeling
- Analytics engineering: KPI marts with business-facing metrics
- ML-assisted operations reporting: anomaly detection and forecast summaries
- Business reporting: automated Excel workbook with charts and executive views
- Reproducible local development: Docker, CLI, tests, CI, and troubleshooting guides

## Who It’s For
- Energy analysts who need weekly signals on price, utilization, and inventory
- Data engineers building reliable commodity reporting pipelines
- Hiring managers reviewing end-to-end analytics systems work
- Developers who want a well-structured, runnable Python + Postgres project

## Pipeline Overview
```
Extract -> Load -> KPI Mart -> Anomaly Detection -> Forecast -> Visualize -> Excel Export
```

## What You Get After a Fresh Run
- `output/extracted_observations.csv` — normalized EIA series data (CSV)
- PostgreSQL tables and marts (`dim_*`, `fact_*`, `mart_*`)
- KPI mart: `mart_weekly_ops_kpis`
- Anomaly output: `mart_anomalies`
- Forecast output: `mart_forecasts`
- `output/charts/*.png` — KPI, anomaly, and forecast charts
- `output/energy_ops_weekly_report.xlsx` — Excel workbook with embedded charts

## Architecture Summary
- Extract: config-driven EIA series ingestion
- Load: dimensional model with facts and dimensions
- KPI Mart: weekly operational metrics for reporting
- ML: anomaly scoring + next-week forecast summary
- Visualize: chart generation for executive communication
- Export: Excel reporting pack with embedded visuals

## Tech Stack
- Python 3.11+
- PostgreSQL (Docker)
- pandas, requests
- SQLAlchemy + psycopg2
- pydantic-settings
- scikit-learn
- matplotlib
- openpyxl + XlsxWriter
- pytest, ruff

## Database Schema (Core Tables)
- `dim_region`
- `dim_product`
- `fact_energy_observations`
- `mart_weekly_ops_kpis`
- `mart_anomalies`
- `mart_forecasts`
- `etl_run_log`

## Repository Structure
```
config/                      # EIA series configuration
sql/                         # schema and reference SQL
src/energy_ops_control_tower/ # application code
tests/                       # unit + integration tests
docs/                        # architecture and documentation
scripts/                     # debugging utilities (db_probe)
output/                      # runtime artifacts (gitignored)
```

## Example Outputs
- Chart images in `output/charts/`
- Final report in `output/energy_ops_weekly_report.xlsx`
- Normalized extract in `output/extracted_observations.csv`

Add screenshots of the workbook/charts under `docs/assets/` for GitHub presentation.

## Quick Start
From the repository root:
1. Create a virtual environment:
```
python -m venv .venv
source .venv/bin/activate
```
2. Install dependencies:
```
pip install -e ".[dev]"
```
3. Create `.env`:
```
cp .env.example .env
```
Do not commit `.env` (it is gitignored).
4. Start Postgres:
```
docker compose up -d db
```
5. Run the pipeline:
```
python -m energy_ops_control_tower.cli run-all
```
6. Open the report:
```
output/energy_ops_weekly_report.xlsx
```

## Local Setup (Detailed)
- Use host `127.0.0.1` and port `5433` to avoid `localhost` IPv6 resolution issues on macOS.
- If you change database credentials, reset the volume:
```
docker compose down -v && docker compose up -d db
```
- The app loads `.env` via pydantic. VS Code terminal injection can preserve stale env vars.
- Recommendation: disable VS Code `python.terminal.useEnvFile` for this project.

## Docker/Postgres Notes
- The Postgres container publishes `5433 -> 5432` on the host.
- Health status may briefly show `starting`; wait until `healthy` before running the pipeline.
- The database password is only applied on first volume initialization. Reset the volume if you change credentials.

## Environment Variables
| Variable | Description |
| --- | --- |
| `POSTGRES_HOST` | Host for the Docker-published Postgres port (`127.0.0.1`) |
| `POSTGRES_PORT` | Published port (`5433`) |
| `POSTGRES_DB` | Database name (`energy_ops`) |
| `POSTGRES_USER` | Database user (`energy`) |
| `POSTGRES_PASSWORD` | Database password (`energy`) |
| `POSTGRES_SSLMODE` | SSL mode (`disable`) |
| `DATABASE_URL` | Full DSN (must match `POSTGRES_*`) |
| `POSTGRES_DSN` | Deprecated legacy override (should be blank) |

Configuration precedence:
- `DATABASE_URL` must match `POSTGRES_*` fields.
- Conflicts raise a clear configuration error.

## CLI Commands
```
python -m energy_ops_control_tower.cli run-all
python -m energy_ops_control_tower.cli run-all --skip-ml
python -m energy_ops_control_tower.cli run-all --skip-visuals

python -m energy_ops_control_tower.cli extract
python -m energy_ops_control_tower.cli load
python -m energy_ops_control_tower.cli build-marts
python -m energy_ops_control_tower.cli score-anomalies
python -m energy_ops_control_tower.cli forecast
python -m energy_ops_control_tower.cli visualize
python -m energy_ops_control_tower.cli export-report
```

The project also installs a console script: `energy-ops`.

## Output Artifacts
- `output/extracted_observations.csv`: raw normalized extract
- `output/charts/*.png`: generated charts
- `output/energy_ops_weekly_report.xlsx`: Excel reporting pack

## Visualization Behavior
- Charts are generated under `output/charts/`.
- Charts are embedded into the Excel `Dashboard` sheet when available.
- If matplotlib is missing, visualization is skipped with a warning and the report is still created.
- Expected charts: weekly price trend, top movers, anomalies, forecast.

## Quality Checks
- Lint: `make lint`
- Tests: `make test`
- CLI smoke: `python -m energy_ops_control_tower.cli --help`

## Verification Checklist
- Docker DB is healthy: `docker compose ps`
- DB connectivity: `python scripts/db_probe.py`
- Optional diagnostics: `make doctor`
- Full pipeline runs: `python -m energy_ops_control_tower.cli run-all`
- Outputs exist: CSV, charts, Excel workbook
- Workbook opens and shows embedded charts

## Quick Verify (Minimal)
1. `docker compose up -d db`
2. `python -m energy_ops_control_tower.cli run-all`
3. Confirm files exist in `output/`
4. Open `output/energy_ops_weekly_report.xlsx`

## Troubleshooting
- Port `5432` already allocated: use `5433` (default in `.env.example`).
- Stale env vars in terminal: open a new terminal or `unset DATABASE_URL POSTGRES_* PG*`.
- `localhost` vs `127.0.0.1`: use `127.0.0.1` on macOS to avoid IPv6 issues.
- Docker DB stuck `starting`: wait or restart the container.
- Password auth mismatch: reset volume with `docker compose down -v`.
- Missing matplotlib: `pip install matplotlib` or re-install dependencies.
- Some spreadsheet viewers do not support `XLOOKUP`: use Excel or replace with `INDEX/MATCH`.
- Inspect Docker logs: `docker compose logs db --tail=100`
- Inspect `pg_hba.conf` rules:
```
docker compose exec db psql -U energy -d postgres -Atqc "SHOW hba_file;"
docker compose exec db sh -c 'cat "$(psql -U energy -d postgres -Atqc "SHOW hba_file;")"'
```
- Diagnostic-only auth: `POSTGRES_HOST_AUTH_METHOD=trust docker compose up -d db`

## Known Limitations
- EIA series subset is intentionally small for MVP.
- Forecasting is simple trend-based (not a full econometric model).
- PivotTables are manual for portability across Excel versions.

## Future Improvements
- Expand EIA series coverage and regional detail
- Add model monitoring and drift detection
- Add a lightweight API for serving KPIs
- Add scheduled orchestration (cron/Airflow)

## Resume-Ready Summary Bullets
- Built a Python + PostgreSQL energy operations control tower that ingests EIA commodity data, computes weekly KPI marts, flags anomalies, and exports a stakeholder-ready Excel reporting pack.
- Implemented a clean ETL pipeline with schema validation, dimensional modeling, and reproducible analytics layers for operational decision support.
- Automated KPI visualizations and executive dashboards with embedded charts and forecast summaries.
