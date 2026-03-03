import logging

import numpy as np
import pandas as pd
from sqlalchemy import text

from ..load.postgres_loader import check_db_connection, get_engine, log_etl_step

logger = logging.getLogger(__name__)


def score_anomalies() -> int:
    engine = get_engine()
    check_db_connection(engine)
    df = pd.read_sql(
        """
        SELECT week_start, series_id, product_id, region_id, avg_value, wow_change,
               rolling_4w_avg, rolling_4w_volatility
        FROM mart_weekly_ops_kpis
        """,
        engine,
    )
    if df.empty:
        logger.warning("No KPI data found for anomaly scoring")
        return 0

    df["deviation_from_rolling"] = df["avg_value"] - df["rolling_4w_avg"]
    df["z_movement"] = df["deviation_from_rolling"] / df["rolling_4w_volatility"].replace(0, np.nan)
    df["z_movement"] = df["z_movement"].fillna(0)

    logger.info("Starting anomaly scoring")
    use_sklearn = True
    try:
        logger.info("Importing scikit-learn IsolationForest")
        from sklearn.ensemble import IsolationForest  # type: ignore
    except ImportError:
        logger.warning(
            "scikit-learn not available; using fallback z-score anomaly detection"
        )
        use_sklearn = False

    outputs = []
    for series_id, group in df.groupby("series_id"):
        group = group.copy()
        if use_sklearn and len(group) >= 8:
            features = group[
                ["wow_change", "deviation_from_rolling", "z_movement"]
            ].fillna(0)
            model = IsolationForest(n_estimators=200, contamination=0.1, random_state=42)
            model.fit(features)
            preds = model.predict(features)
            scores = model.decision_function(features)

            group["is_anomaly"] = preds == -1
            group["anomaly_score"] = scores
        else:
            group = _fallback_anomaly_detection(group)

        group = _assign_reason_and_explanation(group)
        outputs.append(group)

    if not outputs:
        logger.warning("No anomaly outputs generated")
        return 0

    out = pd.concat(outputs, ignore_index=True)

    with engine.begin() as conn:
        conn.execute(text("DELETE FROM mart_anomalies"))

    out[
        [
            "week_start",
            "series_id",
            "product_id",
            "region_id",
            "avg_value",
            "anomaly_score",
            "is_anomaly",
            "reason_code",
            "explanation",
        ]
    ].rename(columns={"avg_value": "value"}).to_sql(
        "mart_anomalies", engine, if_exists="append", index=False
    )

    log_etl_step(engine, "score_anomalies", "success", len(out), "Scored anomalies")
    logger.info("Scored anomalies: %s rows", len(out))
    return len(out)


def _reason_code(row: pd.Series) -> str:
    if abs(row["z_movement"]) >= 2 and row["wow_change"] > 0:
        return "price_spike_vs_rolling_baseline"
    if abs(row["z_movement"]) >= 2 and row["wow_change"] < 0:
        return "sharp_draw_or_drop"
    if row["rolling_4w_volatility"] == 0:
        return "stale_or_flat_series"
    return "outlier_behavior"


def _explanation(row: pd.Series) -> str:
    return (
        f"WoW change {row['wow_change']:.2f}, deviation {row['deviation_from_rolling']:.2f}, "
        f"z-movement {row['z_movement']:.2f}"
    )


def _fallback_anomaly_detection(group: pd.DataFrame) -> pd.DataFrame:
    group = group.copy()
    group["anomaly_score"] = group["z_movement"].abs()
    group["is_anomaly"] = group["anomaly_score"] >= 2.5
    return group


def _assign_reason_and_explanation(group: pd.DataFrame) -> pd.DataFrame:
    group = group.copy()
    group["reason_code"] = group.apply(
        lambda row: _reason_code(row) if row["is_anomaly"] else "normal_behavior",
        axis=1,
    )
    group["explanation"] = group.apply(_explanation, axis=1)
    return group
