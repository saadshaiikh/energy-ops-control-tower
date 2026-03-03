import json
import logging
from pathlib import Path
from typing import Any

import requests

from ..config import settings

logger = logging.getLogger(__name__)

SAMPLE_PATH = Path("data/sample_eia.json")


class EIAClient:
    def __init__(self) -> None:
        self.base_url = settings.eia_base_url
        self.api_key = settings.eia_api_key
        self.use_sample = settings.eia_use_sample

    def fetch_series(self, series_id: str) -> dict[str, Any]:
        if self.use_sample or not self.api_key:
            logger.info("Using sample EIA data for %s", series_id)
            return self._load_sample(series_id)

        params = {"api_key": self.api_key, "series_id": series_id}
        logger.info("Fetching EIA series %s", series_id)
        resp = requests.get(self.base_url, params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def _load_sample(self, series_id: str) -> dict[str, Any]:
        if not SAMPLE_PATH.exists():
            raise FileNotFoundError("Sample data file not found: data/sample_eia.json")
        with SAMPLE_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        payload = data.get(series_id)
        if not payload:
            raise KeyError(f"Sample data missing series_id {series_id}")
        return payload
