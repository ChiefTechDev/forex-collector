from __future__ import annotations
import logging
from supabase import create_client, Client
from config import settings

log = logging.getLogger(__name__)
_supabase: Client | None = None

def _client() -> Client:
    global _supabase
    if _supabase is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
            raise RuntimeError("Supabase credentials are not set.")
        _supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
    return _supabase

def upsert_exchange_rates(rows: list[dict]) -> None:
    """Bulk upsert into exchange_rates on (date, base_currency, target_currency)."""
    if not rows:
        return
    try:
        resp = (
            _client()
            .table("exchange_rates")
            .upsert(rows, on_conflict="date, base_currency, target_currency")
            .execute()
        )
        # Optional: log response.count or resp.data details if needed
        log.debug("Upserted batch of %d rows.", len(rows))
    except Exception as e:
        log.exception("Supabase upsert failed: %s", e)
        raise
