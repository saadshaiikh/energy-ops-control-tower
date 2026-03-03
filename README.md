# Energy Operations Control Tower

A portfolio-grade, operations-focused energy analytics and reporting platform. This project ingests public EIA oil/gas/commodity time series, validates and loads into PostgreSQL, builds weekly KPI marts, flags anomalies, generates a next-week forecast summary, and exports a stakeholder-ready Excel workbook.

## Why This Matters
Energy operations teams need fast, reliable signals on price moves, refinery utilization shifts, inventory builds/draws, and emerging anomalies. This tool provides a repeatable, auditable pipeline that converts public data into decision-ready KPIs and a polished reporting pack.

## What You Get
- **Data Engineering**: repeatable ETL into PostgreSQL
- **Reporting & Analytics**: weekly KPI marts and Excel reporting pack
- **ML/DS**: anomaly detection + next-week forecast summary
- **Software Engineering**: structured repo, tests, CI, VS Code tasks

## Architecture (Pipeline)
```
Extract -> Validate -> Load -> Transform -> Mart -> ML -> Excel Export
```

**Key layers**
- **Extract**: pull EIA time series (config-driven)
- **Validate**: schema & data-quality checks
- **Load**: normalized facts + dimensions in PostgreSQL
- **Transform/Mart**: weekly KPI layer for reporting
- **ML**: anomaly scoring and simple forecast summary
- **Export**: stakeholder-ready Excel workbook

## Tech Stack
- Python 3.11+
- PostgreSQL (Docker)
- pandas, requests
- SQLAlchemy + psycopg2
- pydantic-settings
- scikit-learn
- openpyxl + XlsxWriter
- pytest, ruff

## Database Schema Overview
Core tables (see `sql/schema.sql`):
- `dim_region`
- `dim_product`
- `fact_energy_observations`
- `mart_weekly_ops_kpis`
- `mart_anomalies`
- `mart_forecasts`
- `etl_run_log`

## Local Setup
1. Create `.env` from example:
```
cp .env.example .env
```
2. (Optional) Add your EIA API key and set `EIA_USE_SAMPLE=0` in `.env` for live data.
3. Start Postgres:
```
docker compose up -d db
```
4. Create virtual environment and install:
```
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Run The Pipeline
Run all steps end-to-end:
```
energy-ops run-all
```
Run individual steps:
```
energy-ops extract
energy-ops load
energy-ops build-marts
energy-ops score-anomalies
energy-ops forecast
energy-ops export-report
```

## Excel Output
The report is generated at:
```
output/energy_ops_weekly_report.xlsx
```
Sheets:
- Executive_Summary
- Weekly_KPIs
- Anomalies
- Forecast
- Data_Dictionary
- Dashboard
- Pivot_Source

**PivotTable note**: Excel PivotTables are intentionally not generated programmatically for portability. The `Pivot_Source` sheet is ready for a 1-minute manual PivotTable setup (see `docs/architecture.md`).

## ML Layer
- **Anomaly detection**: IsolationForest using weekly features (WoW delta, deviation from rolling mean, z-score movement)
- **Forecast summary**: lightweight linear trend + EWMA fallback

## Known Limitations / Future Improvements
- Expand EIA series catalog and add more regional granularity
- Add model monitoring / drift checks
- Include a lightweight API layer for serving KPIs
- Build a scheduled runner (cron/Airflow)

## Suggested Resume Bullets
- Built a Python + PostgreSQL energy operations control tower that ingests EIA commodity data, computes weekly KPI marts, detects anomalies, and delivers an executive Excel reporting pack.
- Implemented a clean ETL pipeline with schema validation, dimensional modeling, and reproducible analytics layers for operational decision support.
- Delivered a stakeholder-ready Excel dashboard with automated charts, conditional formatting, and forecast summaries.

## Commands Cheatsheet
```
make setup
make run
make export-report
make test
make lint
```
