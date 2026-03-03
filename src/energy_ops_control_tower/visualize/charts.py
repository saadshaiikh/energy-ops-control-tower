import logging
from pathlib import Path

import pandas as pd

from ..load.postgres_loader import check_db_connection, get_engine

logger = logging.getLogger(__name__)


CHART_FILENAMES = {
    "weekly_price_trend": "weekly_price_trend.png",
    "top_movers": "top_movers.png",
    "anomalies": "anomalies.png",
    "forecast": "forecast.png",
}


def generate_charts(output_dir: str = "output/charts") -> list[Path]:
    logger.info("Starting visualization stage")
    try:
        logger.info("Importing matplotlib")
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt  # type: ignore
    except ModuleNotFoundError:
        logger.warning("Visualization skipped: matplotlib is not installed")
        return []

    engine = get_engine()
    check_db_connection(engine)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    kpis = pd.read_sql(
        """
        SELECT k.week_start, k.series_id, k.avg_value, k.wow_change,
               p.product_code, p.category
        FROM mart_weekly_ops_kpis k
        JOIN dim_product p ON k.product_id = p.product_id
        ORDER BY k.week_start
        """,
        engine,
    )

    anomalies = pd.read_sql(
        """
        SELECT a.week_start, a.series_id, a.value, a.is_anomaly, p.product_code
        FROM mart_anomalies a
        JOIN dim_product p ON a.product_id = p.product_id
        ORDER BY a.week_start
        """,
        engine,
    )

    forecasts = pd.read_sql(
        """
        SELECT f.week_start, f.series_id, f.forecast_value, f.lower_bound, f.upper_bound,
               p.product_code
        FROM mart_forecasts f
        JOIN dim_product p ON f.product_id = p.product_id
        ORDER BY f.week_start
        """,
        engine,
    )

    chart_paths: list[Path] = []
    for fn in [
        _plot_weekly_price_trend,
        _plot_top_movers,
        _plot_anomalies,
        _plot_forecast,
    ]:
        path = fn(kpis, anomalies, forecasts, output_path, plt)
        if path:
            chart_paths.append(path)

    logger.info("Generated %s charts in %s", len(chart_paths), output_path)
    return chart_paths


def _plot_weekly_price_trend(
    kpis: pd.DataFrame,
    anomalies: pd.DataFrame,
    forecasts: pd.DataFrame,
    output_path: Path,
    plt,
) -> Path | None:
    if kpis.empty:
        return None

    data = kpis.copy()
    data["week_start"] = pd.to_datetime(data["week_start"])
    price_data = data[data["category"] == "price"]
    if price_data.empty:
        price_data = data[data["product_code"].isin(["crude_oil", "natural_gas"])]
    if price_data.empty:
        price_data = data

    pivot = (
        price_data.groupby(["week_start", "product_code"], as_index=False)
        .agg(avg_value=("avg_value", "mean"))
        .pivot(index="week_start", columns="product_code", values="avg_value")
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    pivot.plot(ax=ax)
    ax.set_title("Weekly Average Price Trend")
    ax.set_ylabel("Avg Value")
    ax.set_xlabel("Week")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()

    out = output_path / CHART_FILENAMES["weekly_price_trend"]
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _plot_top_movers(
    kpis: pd.DataFrame,
    anomalies: pd.DataFrame,
    forecasts: pd.DataFrame,
    output_path: Path,
    plt,
) -> Path | None:
    if kpis.empty:
        return None

    data = kpis.copy()
    data["week_start"] = pd.to_datetime(data["week_start"])
    latest_week = data["week_start"].max()
    latest = data[data["week_start"] == latest_week].copy()
    latest["abs_move"] = latest["wow_change"].abs()
    top = latest.sort_values("abs_move", ascending=False).head(8)
    if top.empty:
        return None

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(top["product_code"].astype(str), top["wow_change"])
    ax.set_title("Top Movers (WoW Change)")
    ax.set_ylabel("Week-over-Week Change")
    ax.set_xlabel("Product")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()

    out = output_path / CHART_FILENAMES["top_movers"]
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _plot_anomalies(
    kpis: pd.DataFrame,
    anomalies: pd.DataFrame,
    forecasts: pd.DataFrame,
    output_path: Path,
    plt,
) -> Path | None:
    if anomalies.empty:
        return None

    data = anomalies.copy()
    data["week_start"] = pd.to_datetime(data["week_start"])

    series_rank = (
        data[data["is_anomaly"]]
        .groupby("series_id")
        .size()
        .sort_values(ascending=False)
    )
    series_id = series_rank.index[0] if not series_rank.empty else data["series_id"].iloc[0]

    series = data[data["series_id"] == series_id].sort_values("week_start")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(series["week_start"], series["value"], marker="o", label="Value")
    flagged = series[series["is_anomaly"]]
    if not flagged.empty:
        ax.scatter(flagged["week_start"], flagged["value"], color="red", label="Anomaly")
    ax.set_title(f"Anomalies: {series_id}")
    ax.set_ylabel("Value")
    ax.set_xlabel("Week")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()

    out = output_path / CHART_FILENAMES["anomalies"]
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _plot_forecast(
    kpis: pd.DataFrame,
    anomalies: pd.DataFrame,
    forecasts: pd.DataFrame,
    output_path: Path,
    plt,
) -> Path | None:
    if forecasts.empty or kpis.empty:
        return None

    forecasts = forecasts.copy()
    forecasts["week_start"] = pd.to_datetime(forecasts["week_start"])
    kpis = kpis.copy()
    kpis["week_start"] = pd.to_datetime(kpis["week_start"])

    series_id = forecasts["series_id"].iloc[0]
    history = kpis[kpis["series_id"] == series_id].sort_values("week_start").tail(12)
    fc = forecasts[forecasts["series_id"] == series_id].iloc[-1]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(history["week_start"], history["avg_value"], marker="o", label="History")
    ax.errorbar(
        fc["week_start"],
        fc["forecast_value"],
        yerr=[[fc["forecast_value"] - fc["lower_bound"]], [fc["upper_bound"] - fc["forecast_value"]]],
        fmt="o",
        color="green",
        label="Forecast",
    )
    ax.set_title(f"Forecast: {series_id}")
    ax.set_ylabel("Value")
    ax.set_xlabel("Week")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()

    out = output_path / CHART_FILENAMES["forecast"]
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
