import pandas as pd

from energy_ops_control_tower.transform.feature_engineering import build_weekly_features


def test_build_weekly_features():
    df = pd.DataFrame(
        {
            "series_id": ["A"] * 4,
            "product": ["crude_oil"] * 4,
            "region": ["us"] * 4,
            "observation_date": [
                "2025-01-01",
                "2025-01-08",
                "2025-01-15",
                "2025-01-22",
            ],
            "value": [70, 72, 71, 73],
        }
    )
    weekly = build_weekly_features(df)
    assert "wow_change" in weekly.columns
    assert len(weekly) >= 3
