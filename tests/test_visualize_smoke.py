import pandas as pd

from energy_ops_control_tower.visualize.charts import generate_charts


def test_generate_charts_returns_list(monkeypatch):
    # Avoid DB dependency in unit tests
    monkeypatch.setattr(
        "energy_ops_control_tower.visualize.charts.get_engine",
        lambda: None,
    )
    monkeypatch.setattr(
        "energy_ops_control_tower.visualize.charts.check_db_connection",
        lambda _engine: None,
    )
    monkeypatch.setattr(
        "energy_ops_control_tower.visualize.charts.pd.read_sql",
        lambda *_args, **_kwargs: pd.DataFrame(),
    )

    result = generate_charts(output_dir="output/charts_test")
    assert isinstance(result, list)
