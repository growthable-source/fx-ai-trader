"""Incremental candle collection.

`collect()` is what the every-5-minutes cron runs on Render. For each pair
it finds the most recent stored candle and asks OANDA for everything
since. On a cold start (no rows for that instrument yet) it falls back to
a small lookback window so we have something to compute signals on
without triggering a full backfill.
"""
from __future__ import annotations

from dataclasses import dataclass

import structlog

from .oanda import GRANULARITY_DELTA, MAX_CANDLES_PER_REQUEST, OandaClient
from .store import CandleStore

# Cold-start lookback when we've never seen a pair before. 200 M5 bars
# covers ~16 hours, 200 H1 bars covers ~8 days — enough for the signal
# service to bootstrap, but small enough not to look like a backfill.
COLD_START_BARS = 200


@dataclass
class CollectResult:
    instrument: str
    granularity: str
    fetched: int
    written: int


def collect(
    *,
    pairs: list[str],
    granularity: str,
    oanda: OandaClient,
    store: CandleStore,
    log: structlog.stdlib.BoundLogger | None = None,
) -> list[CollectResult]:
    """Fetch and upsert any missing candles for every pair.

    Returns one `CollectResult` per pair. Errors against a single pair are
    logged and don't abort the run — the cron should still try the rest.
    """
    log = log or structlog.get_logger(__name__)
    delta = GRANULARITY_DELTA[granularity]
    results: list[CollectResult] = []

    for pair in pairs:
        try:
            latest = store.latest_ts(pair, granularity)
            if latest is None:
                candles = oanda.candles(
                    pair, granularity, count=COLD_START_BARS
                )
                mode = "cold_start"
            else:
                # Advance past the last stored bar so we don't refetch it.
                from_ts = latest + delta
                candles = oanda.candles(
                    pair,
                    granularity,
                    from_ts=from_ts,
                    count=MAX_CANDLES_PER_REQUEST,
                )
                mode = "incremental"

            written = store.upsert_candles(candles)
            latest_after = candles[-1].ts.isoformat() if candles else None
            log.info(
                "collected",
                pair=pair,
                granularity=granularity,
                mode=mode,
                fetched=len(candles),
                written=written,
                latest_ts=latest_after,
            )
            results.append(
                CollectResult(
                    instrument=pair,
                    granularity=granularity,
                    fetched=len(candles),
                    written=written,
                )
            )
        except Exception as exc:
            log.error(
                "collect_failed",
                pair=pair,
                granularity=granularity,
                error=str(exc),
                exc_info=True,
            )
            results.append(
                CollectResult(
                    instrument=pair,
                    granularity=granularity,
                    fetched=0,
                    written=0,
                )
            )

    return results
