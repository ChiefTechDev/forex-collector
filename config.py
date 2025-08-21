from __future__ import annotations
import os
from datetime import date
from dataclasses import dataclass

def _bool(val: str | None, default: bool) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "y", "on"}

@dataclass(frozen=True)
class Settings:
    SUPABASE_URL: str
    SUPABASE_KEY: str
    COLLECTION_TIME: str
    RETRY_TIMES: list[str]
    TIMEZONE: str
    LOG_LEVEL: str
    DATA_DIR: str
    START_DATE: date
    BACKFILL_ON_START: bool

settings = Settings(
    SUPABASE_URL=os.environ.get("SUPABASE_URL", ""),
    SUPABASE_KEY=os.environ.get("SUPABASE_KEY", ""),
    COLLECTION_TIME=os.environ.get("COLLECTION_TIME", "16:30"),
    RETRY_TIMES=[t.strip() for t in os.environ.get("RETRY_TIMES", "17:30,18:30").split(",") if t.strip()],
    TIMEZONE=os.environ.get("TIMEZONE", "Europe/Zurich"),
    LOG_LEVEL=os.environ.get("LOG_LEVEL", "INFO").upper(),
    DATA_DIR=os.environ.get("DATA_DIR", "data"),
    START_DATE=date.fromisoformat(os.environ.get("START_DATE", "2024-01-01")),
    BACKFILL_ON_START=_bool(os.environ.get("BACKFILL_ON_START"), True),
)
