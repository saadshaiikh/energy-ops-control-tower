import logging
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from ..config import settings
from .eia_client import EIAClient

logger = logging.getLogger(__name__)


def load_series_config(config_path: str = "config/eia_series.yml") -> list[dict[str, Any]]:
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing config: {config_path}")
    with path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg.get("series", [])


def parse_eia_date(date_str: str) -> pd.Timestamp | None:
    if not date_str:
        return None
    date_str = str(date_str)
    try:
        if "W" in date_str and len(date_str) == 7:
            # Format like 2023W05
            year = int(date_str[:4])
            week = int(date_str[-2:])
            return pd.to_datetime(f"{year}-W{week}-1", format="%Y-W%W-%w")
        if len(date_str) == 4:
            return pd.to_datetime(f"{date_str}-01-01")
        if len(date_str) == 6:
            return pd.to_datetime(date_str + "01", format="%Y%m%d")
        if len(date_str) == 8:
            return pd.to_datetime(date_str, format="%Y%m%d")
        return pd.to_datetime(date_str, errors="coerce")
    except Exception:
        return None


def parse_series_payload(payload: dict[str, Any], meta: dict[str, Any]) -> pd.DataFrame:
    series = payload.get("series", [])
    if not series:
        return pd.DataFrame()
    s = series[0]
    data = s.get("data", [])
    rows = []
    for date_str, value in data:
        ts = parse_eia_date(date_str)
        if ts is None or pd.isna(ts):
            continue
        rows.append(
            {
                "series_id": s.get("series_id"),
                "observation_date": ts.date(),
                "value": value,
                "unit": s.get("units") or meta.get("unit"),
                "frequency": s.get("f") or meta.get("frequency"),
                "product": meta.get("product"),
                "region": meta.get("region"),
                "display_name": meta.get("display_name"),
                "category": meta.get("category"),
                "notes": meta.get("notes"),
            }
        )
    return pd.DataFrame(rows)


def fetch_all_series() -> pd.DataFrame:
    client = EIAClient()
    series_config = load_series_config()
    frames: list[pd.DataFrame] = []
    for meta in series_config:
        series_id = meta["id"]
        payload = client.fetch_series(series_id)
        frame = parse_series_payload(payload, meta)
        if frame.empty:
            logger.warning("No data for series %s", series_id)
            continue
        frames.append(frame)
    if not frames:
        raise RuntimeError("No series data retrieved")
    df = pd.concat(frames, ignore_index=True)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["value", "observation_date"])
    logger.info("Fetched %s observations", len(df))
    return df
