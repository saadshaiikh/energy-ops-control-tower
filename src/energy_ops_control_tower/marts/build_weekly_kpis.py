import logging
from datetime import timedelta

import pandas as pd
from sqlalchemy import text

from ..load.postgres_loader import check_db_connection, get_engine, log_etl_step
from ..transform.feature_engineering import build_weekly_features

logger = logging.getLogger(__name__)


def enrich_weekly_kpis(weekly: pd.DataFrame) -> pd.DataFrame:
    enriched = weekly.copy()
    if enriched.empty:
        return enriched

    enriched["trend_direction"] = enriched.apply(
        lambda row: "up" if row["avg_value"] > row["rolling_4w_avg"] else "down",
        axis=1,
    )
    enriched["inventory_build_draw"] = enriched.apply(
        lambda row: row["wow_change"] if "inventory" in str(row["product"]) else 0,
        axis=1,
    )
    enriched["utilization_trend"] = enriched.apply(
        lambda row: row["wow_change"] if "utilization" in str(row["product"]) else 0,
        axis=1,
    )

    latest_week = pd.to_datetime(enriched["week_start"]).max()
    stale_cutoff = latest_week - timedelta(days=14)
    enriched["stale_flag"] = pd.to_datetime(enriched["week_start"]) < stale_cutoff
    return enriched


def build_weekly_kpis() -> int:
    engine = get_engine()
    check_db_connection(engine)
    df = pd.read_sql(
        """
        SELECT f.series_id, f.observation_date, f.value, f.unit, f.frequency,
               p.product_code AS product, r.region_code AS region
        FROM fact_energy_observations f
        JOIN dim_product p ON f.product_id = p.product_id
        JOIN dim_region r ON f.region_id = r.region_id
        """,
        engine,
    )

    weekly = build_weekly_features(df)
    if weekly.empty:
        raise RuntimeError("No weekly data to build marts")

    weekly = enrich_weekly_kpis(weekly)

    with engine.begin() as conn:
        conn.execute(text("DELETE FROM mart_weekly_ops_kpis"))
    weekly_out = weekly[
        [
            "week_start",
            "series_id",
            "product",
            "region",
            "avg_value",
            "wow_change",
            "rolling_4w_avg",
            "rolling_4w_volatility",
            "trend_direction",
            "inventory_build_draw",
            "utilization_trend",
            "stale_flag",
        ]
    ].copy()

    # Map product/region to IDs
    product_dim = pd.read_sql("SELECT product_id, product_code FROM dim_product", engine)
    region_dim = pd.read_sql("SELECT region_id, region_code FROM dim_region", engine)
    weekly_out = (
        weekly_out.merge(product_dim, left_on="product", right_on="product_code")
        .merge(region_dim, left_on="region", right_on="region_code")
        .drop(columns=["product", "region", "product_code", "region_code"])
    )

    weekly_out.to_sql("mart_weekly_ops_kpis", engine, if_exists="append", index=False)
    log_etl_step(engine, "build_weekly_kpis", "success", len(weekly_out), "Built KPI mart")
    logger.info("Built weekly KPI mart with %s rows", len(weekly_out))
    return len(weekly_out)
