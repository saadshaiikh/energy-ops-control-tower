import pandas as pd

from energy_ops_control_tower.quality.validators import validate_observations


def test_validate_observations_detects_issues():
    df = pd.DataFrame(
        {
            "series_id": ["A", "A"],
            "observation_date": ["2025-01-01", "2025-01-01"],
            "value": [1.0, None],
        }
    )
    issues = validate_observations(df)
    messages = [i.message for i in issues]
    assert any("Missing values" in m for m in messages)
    assert any("Duplicate observations" in m for m in messages)
