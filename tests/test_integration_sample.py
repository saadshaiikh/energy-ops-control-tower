from energy_ops_control_tower import config
from energy_ops_control_tower.extract.fetch_series import fetch_all_series


def test_fetch_sample_series(monkeypatch):
    monkeypatch.setattr(config.settings, "eia_use_sample", True)
    df = fetch_all_series()
    assert not df.empty
