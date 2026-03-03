import pandas as pd


def clean_observations(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    cleaned["observation_date"] = pd.to_datetime(cleaned["observation_date"]).dt.date
    cleaned["value"] = pd.to_numeric(cleaned["value"], errors="coerce")
    cleaned = cleaned.dropna(subset=["value", "observation_date"]).drop_duplicates(
        subset=["series_id", "observation_date"]
    )
    return cleaned
