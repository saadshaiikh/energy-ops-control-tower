import logging
from pathlib import Path

import pandas as pd

from .extract.fetch_series import fetch_all_series
from .quality.validators import summarize_issues, validate_observations
from .transform.clean_observations import clean_observations
from .load.postgres_loader import load_facts
from .marts.build_weekly_kpis import build_weekly_kpis
from .ml.anomaly_detection import score_anomalies as _score_anomalies
from .ml.forecasting import generate_forecasts
from .export.excel_report import export_excel_report

logger = logging.getLogger(__name__)

EXTRACT_PATH = Path("output/extracted_observations.csv")


def extract() -> pd.DataFrame:
    df = fetch_all_series()
    df = clean_observations(df)
    issues = validate_observations(df)
    if issues:
        logger.warning("Validation issues: %s", summarize_issues(issues))
    EXTRACT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(EXTRACT_PATH, index=False)
    logger.info("Extracted data saved to %s", EXTRACT_PATH)
    return df


def load() -> int:
    if EXTRACT_PATH.exists():
        df = pd.read_csv(EXTRACT_PATH, parse_dates=["observation_date"])
    else:
        df = extract()
    return load_facts(df)


def build_marts() -> int:
    return build_weekly_kpis()


def score_anomalies() -> int:
    return _score_anomalies()


def forecast() -> int:
    return generate_forecasts()


def export_report() -> None:
    export_excel_report()


def run_all() -> None:
    extract()
    load()
    build_marts()
    score_anomalies()
    forecast()
    export_report()
