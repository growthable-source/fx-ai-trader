"""Historical candle backfill.

Pulls multi-year history for every configured pair across one or more
granularities (M5 + H1 by default). Pages through OANDA in 5000-candle
chunks, sleeps briefly between pages to stay polite, and upserts so the
job is idempotent — re-running picks up where it left off.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import structlog

from .oanda import MAX_CANDLES_PER_REQUEST, OandaClient
from .store import CandleStore

# Default delay between consecutive pages of the same paginated fetch.
# OANDA practice tolerates ~120 req/sec; this keeps us at ~5 req/sec which
# is plenty fast and well clear of rate limits.
DEFAULT_PAGE_DELAY_SECONDS = 0.2


@dataclass
class BackfillResult:
    instrument: str
    granularity: str
    pages: int
    fetched: int
    written: int


def backfill(
    *,
    pairs: list[str],
    granularities: list[str],
    years: int,
    oanda: OandaClient,
    store: CandleStore,
    log: structlog.stdlib.BoundLogger | None = None,
    page_delay_seconds: float = DEFAULT_PAGE_DELAY_SECONDS,
    page_size: int = MAX_CANDLES_PER_REQUEST,
    sleep: callable = time.sleep,
) -> list[BackfillResult]:
    """Backfill `years` of history for each (pair, granularity) combination.

    Returns one result per combination. Failures against one combination are
    logged and don't abort the run.
    """
    log = log or structlog.get_logger(__name__)
    start_ts = datetime.now(tz=timezone.utc) - timedelta(days=365 * years)
    results: list[BackfillResult] = []

    for pair in pairs:
        for gran in granularities:
            pages = 0
            fetched = 0
            written = 0
            try:
                for page in oanda.candles_paginated(
                    pair,
                    gran,
                    start=start_ts,
                    page_size=page_size,
                ):
                    pages += 1
                    fetched += len(page)
                    written += store.upsert_candles(page)
                    log.info(
                        "backfill_page",
                        pair=pair,
                        granularity=gran,
                        page=pages,
                        size=len(page),
                        last_ts=page[-1].ts.isoformat(),
                    )
                    sleep(page_delay_seconds)
                log.info(
                    "backfill_done",
                    pair=pair,
                    granularity=gran,
                    pages=pages,
                    fetched=fetched,
                    written=written,
                )
            except Exception as exc:
                log.error(
                    "backfill_failed",
                    pair=pair,
                    granularity=gran,
                    error=str(exc),
                    exc_info=True,
                )
            results.append(
                BackfillResult(
                    instrument=pair,
                    granularity=gran,
                    pages=pages,
                    fetched=fetched,
                    written=written,
                )
            )

    return results
