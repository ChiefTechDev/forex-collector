#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
import time
import logging
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from config import settings
from ecb import ensure_daily_ecb_archive, new_converter
from collector import collect_for_date
from db import upsert_exchange_rates
from util import daterange, chunked

log = logging.getLogger(__name__)

def run_collection(target_date: date | None = None) -> None:
    """Collect and upsert 82 records for target_date (defaults to 'today' in TZ)."""
    tz = ZoneInfo(settings.TIMEZONE)
    today_tz = datetime.now(tz).date()
    target_date = target_date or today_tz

    # Ensure we have today's historical file (single download/day)
    archive_path = ensure_daily_ecb_archive()
    strict_c = new_converter(archive_path, fallback=False)
    fb_c = new_converter(archive_path, fallback=True)

    records, meta = collect_for_date(
        target_date=target_date,
        strict_converter=strict_c,
        fb_converter=fb_c,
        start_date=settings.START_DATE,
    )

    if meta["used_fallback"]:
        log.warning(
            "Using fallback rates for %s from %s (missing ECB publication for target date).",
            target_date, meta["effective_date"]
        )

    # Bulk upsert in small chunks for robustness
    total = 0
    for batch in chunked(records, 200):
        upsert_exchange_rates(batch)
        total += len(batch)
    log.info("Upserted %d exchange rate rows for %s.", total, target_date.isoformat())


def backfill() -> None:
    """Backfill from START_DATE to 'today' (inclusive) with business-day detection."""
    tz = ZoneInfo(settings.TIMEZONE)
    today_tz = datetime.now(tz).date()
    archive_path = ensure_daily_ecb_archive()
    strict_c = new_converter(archive_path, fallback=False)
    fb_c = new_converter(archive_path, fallback=True)

    for d in daterange(settings.START_DATE, today_tz):
        try:
            records, meta = collect_for_date(
                target_date=d,
                strict_converter=strict_c,
                fb_converter=fb_c,
                start_date=settings.START_DATE,
            )
            if meta["used_fallback"]:
                log.info("Backfill %s uses fallback from %s.", d, meta["effective_date"])

            for batch in chunked(records, 200):
                upsert_exchange_rates(batch)
        except Exception:
            log.exception("Backfill failed for %s; continuing.", d)


def schedule_jobs(sched: BlockingScheduler) -> None:
    tz = ZoneInfo(settings.TIMEZONE)

    # Main collection time
    hh, mm = settings.COLLECTION_TIME.split(":")
    sched.add_job(
        run_collection,
        trigger=CronTrigger(hour=int(hh), minute=int(mm), timezone=tz),
        id="collect-main",
        replace_existing=True,
    )

    # Retries
    for i, t in enumerate(settings.RETRY_TIMES):
        hh, mm = t.split(":")
        sched.add_job(
            run_collection,
            trigger=CronTrigger(hour=int(hh), minute=int(mm), timezone=tz),
            id=f"collect-retry-{i+1}",
            replace_existing=True,
        )


if __name__ == "__main__":
    from logger_setup import configure_logging
    configure_logging(settings.LOG_LEVEL, settings.TIMEZONE)

    log.info("Starting FX collector. TZ=%s", settings.TIMEZONE)

    if settings.BACKFILL_ON_START:
        log.info("Running initial backfill from %s ...", settings.START_DATE)
        backfill()

    sched = BlockingScheduler()
    schedule_jobs(sched)
    log.info(
        "Scheduled jobs at %s and retries %s (TZ=%s).",
        settings.COLLECTION_TIME, settings.RETRY_TIMES, settings.TIMEZONE
    )

    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Shutting down.")
        sys.exit(0)
