import pandas as pd


def build_weekly_features(df: pd.DataFrame) -> pd.DataFrame:
    temp = df.copy()
    temp["observation_date"] = pd.to_datetime(temp["observation_date"])
    temp["week_start"] = temp["observation_date"].dt.to_period("W-MON").dt.start_time.dt.date

    weekly = (
        temp.groupby(["series_id", "product", "region", "week_start"], as_index=False)
        .agg(avg_value=("value", "mean"))
        .sort_values(["series_id", "week_start"])
    )

    weekly["wow_change"] = weekly.groupby("series_id")["avg_value"].diff()
    weekly["rolling_4w_avg"] = (
        weekly.groupby("series_id")["avg_value"].rolling(4, min_periods=1).mean().reset_index(0, drop=True)
    )
    weekly["rolling_4w_volatility"] = (
        weekly.groupby("series_id")["avg_value"].rolling(4, min_periods=2).std().reset_index(0, drop=True)
    )
    weekly["deviation_from_rolling"] = weekly["avg_value"] - weekly["rolling_4w_avg"]
    weekly["z_movement"] = weekly["deviation_from_rolling"] / weekly["rolling_4w_volatility"].replace(0, pd.NA)
    weekly["z_movement"] = weekly["z_movement"].fillna(0)

    return weekly
