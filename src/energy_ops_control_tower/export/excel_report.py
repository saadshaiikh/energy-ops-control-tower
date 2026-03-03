import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
import yaml

from ..config import settings
from ..load.postgres_loader import check_db_connection, get_engine

logger = logging.getLogger(__name__)


def export_excel_report() -> Path:
    engine = get_engine()
    check_db_connection(engine)
    output_dir = Path(settings.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "energy_ops_weekly_report.xlsx"

    kpis = pd.read_sql(
        """
        SELECT k.week_start, k.series_id, p.product_code, r.region_code,
               k.avg_value, k.wow_change, k.rolling_4w_avg, k.rolling_4w_volatility,
               k.trend_direction, k.inventory_build_draw, k.utilization_trend, k.stale_flag
        FROM mart_weekly_ops_kpis k
        JOIN dim_product p ON k.product_id = p.product_id
        JOIN dim_region r ON k.region_id = r.region_id
        ORDER BY k.week_start DESC
        """,
        engine,
    )

    anomalies = pd.read_sql(
        """
        SELECT a.week_start, a.series_id, p.product_code, r.region_code,
               a.value, a.anomaly_score, a.is_anomaly, a.reason_code, a.explanation
        FROM mart_anomalies a
        JOIN dim_product p ON a.product_id = p.product_id
        JOIN dim_region r ON a.region_id = r.region_id
        ORDER BY a.week_start DESC
        """,
        engine,
    )

    forecasts = pd.read_sql(
        """
        SELECT f.week_start, f.series_id, p.product_code, r.region_code,
               f.forecast_value, f.lower_bound, f.upper_bound, f.method, f.note
        FROM mart_forecasts f
        JOIN dim_product p ON f.product_id = p.product_id
        JOIN dim_region r ON f.region_id = r.region_id
        ORDER BY f.week_start DESC
        """,
        engine,
    )

    series_cfg = yaml.safe_load(Path("config/eia_series.yml").read_text(encoding="utf-8"))
    data_dict = pd.DataFrame(series_cfg.get("series", []))

    latest_week = kpis["week_start"].max() if not kpis.empty else None
    top_movers = (
        kpis.assign(abs_move=lambda x: x["wow_change"].abs())
        .sort_values("abs_move", ascending=False)
        .head(5)
    )

    exec_summary = pd.DataFrame(
        {
            "Metric": [
                "Latest Week",
                "Total Series",
                "Anomalies Flagged",
                "Top Mover (Series)",
            ],
            "Value": [
                latest_week,
                kpis["series_id"].nunique() if not kpis.empty else 0,
                anomalies["is_anomaly"].sum() if not anomalies.empty else 0,
                top_movers["series_id"].iloc[0] if not top_movers.empty else "N/A",
            ],
        }
    )

    dashboard = (
        kpis.groupby(["week_start", "product_code"], as_index=False)
        .agg(avg_value=("avg_value", "mean"))
        .sort_values(["week_start", "product_code"], ascending=[False, True])
    )

    sheet_frames = {
        "Executive_Summary": exec_summary,
        "Weekly_KPIs": kpis,
        "Anomalies": anomalies,
        "Forecast": forecasts,
        "Data_Dictionary": data_dict,
        "Dashboard": dashboard,
        "Pivot_Source": kpis,
    }

    with pd.ExcelWriter(output_path, engine="xlsxwriter", datetime_format="yyyy-mm-dd") as writer:
        for sheet, frame in sheet_frames.items():
            frame.to_excel(writer, sheet_name=sheet, index=False)

        workbook = writer.book
        header_fmt = workbook.add_format({"bold": True, "bg_color": "#D9E1F2"})

        for sheet, frame in sheet_frames.items():
            worksheet = writer.sheets[sheet]
            worksheet.freeze_panes(1, 0)
            worksheet.autofilter(0, 0, 0, max(1, len(frame.columns) - 1))
            for col_num, value in enumerate(frame.columns):
                worksheet.write(0, col_num, value, header_fmt)

        # Conditional formatting on anomalies
        if not anomalies.empty:
            ws = writer.sheets["Anomalies"]
            ws.conditional_format(
                1,
                6,
                len(anomalies) + 1,
                6,
                {
                    "type": "cell",
                    "criteria": "==",
                    "value": True,
                    "format": workbook.add_format({"bg_color": "#FFC7CE"}),
                },
            )

        # Add an example XLOOKUP in Executive_Summary (row 6)
        ws = writer.sheets["Executive_Summary"]
        ws.write(5, 0, "Example XLOOKUP")
        ws.write_formula(
            5,
            1,
            "=XLOOKUP(\"crude_oil\",Data_Dictionary!C:C,Data_Dictionary!B:B,\"Not found\")",
        )

        # Embed generated charts if available
        ws = writer.sheets["Dashboard"]
        chart_dir = Path(settings.output_dir) / "charts"
        placements = [
            ("weekly_price_trend.png", "E2"),
            ("top_movers.png", "E20"),
            ("anomalies.png", "E38"),
            ("forecast.png", "E56"),
        ]
        for fname, cell in placements:
            img_path = chart_dir / fname
            if img_path.exists():
                ws.insert_image(cell, str(img_path), {"x_scale": 0.9, "y_scale": 0.9})
            else:
                logger.info("Chart missing, skipping embed: %s", img_path)

        # Refresh timestamp
        ws = writer.sheets["Executive_Summary"]
        ws.write(7, 0, "Report Generated")
        ws.write(7, 1, datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"))

    logger.info("Excel report created: %s", output_path)
    return output_path
