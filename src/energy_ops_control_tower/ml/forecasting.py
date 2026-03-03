import logging

import numpy as np
import pandas as pd
from sqlalchemy import text

from ..load.postgres_loader import check_db_connection, get_engine, log_etl_step

logger = logging.getLogger(__name__)


def generate_forecasts() -> int:
    engine = get_engine()
    check_db_connection(engine)
    logger.info("Starting forecast generation")
    try:
        logger.info("Importing scikit-learn LinearRegression")
        from sklearn.linear_model import LinearRegression  # type: ignore
    except ImportError:
        logger.warning("scikit-learn not available; skipping forecast generation")
        return 0
    df = pd.read_sql(
        """
        SELECT week_start, series_id, product_id, region_id, avg_value
        FROM mart_weekly_ops_kpis
        """,
        engine,
    )
    if df.empty:
        logger.warning("No KPI data available for forecasting")
        return 0

    outputs = []
    for series_id, group in df.groupby("series_id"):
        group = group.sort_values("week_start")
        y = group["avg_value"].tail(8).values.astype(float)
        if len(y) < 3:
            continue

        x = np.arange(len(y)).reshape(-1, 1)
        model = LinearRegression()
        model.fit(x, y)
        next_x = np.array([[len(y)]])
        forecast_val = float(model.predict(next_x)[0])
        resid = y - model.predict(x)
        sigma = float(np.std(resid)) if len(resid) > 1 else 0.0
        lower = forecast_val - 1.5 * sigma
        upper = forecast_val + 1.5 * sigma

        outputs.append(
            {
                "week_start": pd.to_datetime(group["week_start"].iloc[-1]).date(),
                "series_id": series_id,
                "product_id": int(group["product_id"].iloc[-1]),
                "region_id": int(group["region_id"].iloc[-1]),
                "forecast_value": forecast_val,
                "lower_bound": lower,
                "upper_bound": upper,
                "method": "linear_regression",
                "note": "Trend-based forecast over last 8 weeks",
            }
        )

    if not outputs:
        return 0

    out = pd.DataFrame(outputs)

    with engine.begin() as conn:
        conn.execute(text("DELETE FROM mart_forecasts"))

    out.to_sql("mart_forecasts", engine, if_exists="append", index=False)
    log_etl_step(engine, "forecast", "success", len(out), "Generated forecasts")
    logger.info("Generated %s forecasts", len(out))
    return len(out)
