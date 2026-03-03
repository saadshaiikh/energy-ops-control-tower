import pandas as pd

from energy_ops_control_tower.ml.anomaly_detection import _reason_code


def test_reason_code_price_spike():
    row = pd.Series({"z_movement": 2.5, "wow_change": 3.0, "rolling_4w_volatility": 1.0})
    assert _reason_code(row) == "price_spike_vs_rolling_baseline"
