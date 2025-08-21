from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import logging
from typing import Iterable

from currency_converter import CurrencyConverter, RateNotFoundError

log = logging.getLogger(__name__)

DECIMAL_Q = Decimal("0.000001")  # 6 dp

def _round6(x: float) -> str:
    # Store as string to be safe with Postgres DECIMAL(18,6)
    return str(Decimal(x).quantize(DECIMAL_Q, rounding=ROUND_HALF_UP))

def _targets_for_base(c: CurrencyConverter, base: str) -> list[str]:
    """All currencies except the base."""
    return sorted([cur for cur in c.currencies if cur != base])

def _effective_business_date(strict_c: CurrencyConverter, target_date: date, floor: date) -> tuple[date, bool]:
    """Find nearest <= valid ECB date by probing EUR→USD without fallbacks."""
    d = target_date
    used_fallback = False
    while d >= floor:
        try:
            _ = strict_c.convert(1.0, "EUR", "USD", date=d)
            return d, used_fallback
        except RateNotFoundError:
            used_fallback = True
            d = d - timedelta(days=1)
    raise RuntimeError(f"No ECB data available on or before {target_date} (floor {floor}).")

def _eur_usd_rate(c: CurrencyConverter, d: date) -> float:
    return float(c.convert(1.0, "EUR", "USD", date=d))

@dataclass
class CollectMeta:
    effective_date: date
    used_fallback: bool

def collect_for_date(
    target_date: date,
    strict_converter: CurrencyConverter,
    fb_converter: CurrencyConverter,
    start_date: date,
) -> tuple[list[dict], dict]:
    """
    Build 82 rows (EUR→others, USD→others) for 'target_date'.
    Converts using 'effective_date' (may be earlier if ECB missing), but stores rows for 'target_date'.
    """
    effective_date, used_fallback = _effective_business_date(strict_converter, target_date, start_date)

    # Precompute EUR→USD
    eur_usd = _eur_usd_rate(fb_converter, effective_date)

    # EUR base pairs
    eur_targets = _targets_for_base(fb_converter, "EUR")
    eur_rows = []
    fb_count = 0

    for tgt in eur_targets:
        try:
            rate = float(strict_converter.convert(1.0, "EUR", tgt, date=effective_date))
        except RateNotFoundError:
            rate = float(fb_converter.convert(1.0, "EUR", tgt, date=effective_date))
            fb_count += 1

        eur_rows.append({
            "date": target_date.isoformat(),
            "base_currency": "EUR",
            "target_currency": tgt,
            "exchange_rate": _round6(rate),
        })

    # USD base pairs (includes EUR)
    usd_targets = _targets_for_base(fb_converter, "USD")
    usd_rows = []
    for tgt in usd_targets:
        if tgt == "EUR":
            usd_to_tgt = 1.0 / eur_usd
        else:
            try:
                eur_to_tgt = float(strict_converter.convert(1.0, "EUR", tgt, date=effective_date))
            except RateNotFoundError:
                eur_to_tgt = float(fb_converter.convert(1.0, "EUR", tgt, date=effective_date))
                fb_count += 1
            usd_to_tgt = eur_to_tgt / eur_usd

        usd_rows.append({
            "date": target_date.isoformat(),
            "base_currency": "USD",
            "target_currency": tgt,
            "exchange_rate": _round6(usd_to_tgt),
        })

    rows = eur_rows + usd_rows
    if len(eur_rows) != len(eur_targets) or len(usd_rows) != len(usd_targets):
        log.warning("Unexpected pair counts: EUR %d/%d, USD %d/%d",
                    len(eur_rows), len(eur_targets), len(usd_rows), len(usd_targets))

    meta = CollectMeta(effective_date=effective_date, used_fallback=(used_fallback or fb_count > 0))
    return rows, {"effective_date": meta.effective_date, "used_fallback": meta.used_fallback}
