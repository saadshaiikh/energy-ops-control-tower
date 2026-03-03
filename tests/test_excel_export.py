from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from energy_ops_control_tower import config
from energy_ops_control_tower.export.excel_report import export_excel_report


def _seed_minimal(engine):
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE dim_product (product_id INTEGER PRIMARY KEY, product_code TEXT)"))
        conn.execute(text("CREATE TABLE dim_region (region_id INTEGER PRIMARY KEY, region_code TEXT)"))
        conn.execute(
            text(
                """
                CREATE TABLE mart_weekly_ops_kpis (
                    week_start TEXT, series_id TEXT, product_id INTEGER, region_id INTEGER,
                    avg_value REAL, wow_change REAL, rolling_4w_avg REAL, rolling_4w_volatility REAL,
                    trend_direction TEXT, inventory_build_draw REAL, utilization_trend REAL, stale_flag BOOLEAN
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE mart_anomalies (
                    week_start TEXT, series_id TEXT, product_id INTEGER, region_id INTEGER,
                    value REAL, anomaly_score REAL, is_anomaly BOOLEAN, reason_code TEXT, explanation TEXT
                )
                """
            )
        )
        conn.execute(
            text(
                """
                CREATE TABLE mart_forecasts (
                    week_start TEXT, series_id TEXT, product_id INTEGER, region_id INTEGER,
                    forecast_value REAL, lower_bound REAL, upper_bound REAL, method TEXT, note TEXT
                )
                """
            )
        )

        conn.execute(text("INSERT INTO dim_product VALUES (1, 'crude_oil')"))
        conn.execute(text("INSERT INTO dim_region VALUES (1, 'us')"))
        conn.execute(
            text(
                """
                INSERT INTO mart_weekly_ops_kpis VALUES
                ('2025-01-06','PET.RWTC.D',1,1,75,1,74,0.5,'up',0,0,false)
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO mart_anomalies VALUES
                ('2025-01-06','PET.RWTC.D',1,1,75,0.1,true,'outlier_behavior','test')
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO mart_forecasts VALUES
                ('2025-01-06','PET.RWTC.D',1,1,76,74,78,'linear_regression','test')
                """
            )
        )


def test_export_excel_report(tmp_path, monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    _seed_minimal(engine)

    new_settings = config.Settings(output_dir=str(tmp_path))
    monkeypatch.setattr(config, "settings", new_settings)
    monkeypatch.setattr("energy_ops_control_tower.export.excel_report.settings", new_settings)
    monkeypatch.setattr("energy_ops_control_tower.export.excel_report.get_engine", lambda: engine)

    out_path = export_excel_report()
    assert Path(out_path).exists()
