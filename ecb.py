from __future__ import annotations
import os
import pathlib
import logging
from datetime import date
import requests
from currency_converter import CurrencyConverter, ECB_URL  # SINGLE_DAY_ECB_URL is also available
# Docs show ECB_URL/SINGLE_DAY_ECB_URL and per-day caching example.  :contentReference[oaicite:4]{index=4}

from config import settings

log = logging.getLogger(__name__)

def ensure_daily_ecb_archive() -> str:
    """Download the full ECB history once per day to a date-stamped file."""
    pathlib.Path(settings.DATA_DIR).mkdir(parents=True, exist_ok=True)
    filename = f"ecb_{date.today():%Y%m%d}.zip"
    path = os.path.join(settings.DATA_DIR, filename)
    if not os.path.isfile(path):
        log.info("Downloading ECB history to %s ...", path)
        resp = requests.get(ECB_URL, timeout=60)
        resp.raise_for_status()
        with open(path, "wb") as f:
            f.write(resp.content)
    else:
        log.debug("ECB history is cached at %s.", path)
    return path

def new_converter(archive_path: str, fallback: bool) -> CurrencyConverter:
    """Build a CurrencyConverter with or without fallback behavior."""
    if fallback:
        # fallback_on_missing_rate_method="last_known" avoids interpolation surprises
        return CurrencyConverter(
            archive_path,
            fallback_on_missing_rate=True,
            fallback_on_wrong_date=True,
            fallback_on_missing_rate_method="last_known",
        )
    return CurrencyConverter(archive_path)
