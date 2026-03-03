import pandas as pd

from energy_ops_control_tower.marts.build_weekly_kpis import enrich_weekly_kpis


def test_enrich_weekly_kpis_trend_and_flags():
    weekly = pd.DataFrame(
        {
            "series_id": ["A", "A"],
            "product": ["crude_inventory", "crude_inventory"],
            "region": ["us", "us"],
            "week_start": ["2025-01-06", "2025-01-13"],
            "avg_value": [100.0, 105.0],
            "wow_change": [None, 5.0],
            "rolling_4w_avg": [100.0, 102.5],
            "rolling_4w_volatility": [0.0, 1.0],
        }
    )
    enriched = enrich_weekly_kpis(weekly)
    assert "trend_direction" in enriched.columns
    assert enriched.loc[1, "trend_direction"] == "up"
    assert enriched.loc[1, "inventory_build_draw"] == 5.0
