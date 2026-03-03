import logging
from pathlib import Path

import pandas as pd

from .extract.fetch_series import fetch_all_series
from .load.postgres_loader import load_facts
from .quality.validators import summarize_issues, validate_observations
from .transform.clean_observations import clean_observations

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
    from .marts.build_weekly_kpis import build_weekly_kpis

    return build_weekly_kpis()


def score_anomalies() -> int:
    from .ml.anomaly_detection import score_anomalies as _score_anomalies

    return _score_anomalies()


def forecast() -> int:
    from .ml.forecasting import generate_forecasts

    return generate_forecasts()


def export_report() -> None:
    from .export.excel_report import export_excel_report

    export_excel_report()

def visualize() -> None:
    from .visualize.charts import generate_charts

    generate_charts()

def run_all(skip_ml: bool = False, skip_visuals: bool = False) -> None:
    extract()
    load()
    build_marts()
    if skip_ml:
        logger.warning("Skipping ML steps (anomaly detection and forecasting)")
    else:
        score_anomalies()
        forecast()
    if skip_visuals:
        logger.warning("Skipping visualization step")
    else:
        visualize()
    export_report()
