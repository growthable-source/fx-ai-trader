"""Persistence layer for the candles table.

A `CandleStore` Protocol so the collect/backfill orchestrators can be tested
against a fake without ever touching Supabase. The real implementation,
`SupabaseCandleStore`, wraps the service-role client from common.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from supabase import Client

from common.models import Candle


class CandleStore(Protocol):
    """The minimal store interface that collect / backfill depend on."""

    def latest_ts(self, instrument: str, granularity: str) -> datetime | None: ...

    def upsert_candles(self, candles: list[Candle]) -> int: ...


def candle_to_row(c: Candle) -> dict:
    """Convert a Candle to a dict suitable for Supabase upsert.

    Decimals are serialized as strings so we don't lose precision in the
    JSON round-trip; Postgres `numeric(18,8)` accepts them just fine.
    """
    return {
        "instrument": c.instrument,
        "granularity": c.granularity,
        "ts": c.ts.astimezone(timezone.utc).isoformat(),
        "o": str(c.o),
        "h": str(c.h),
        "l": str(c.l),
        "c": str(c.c),
        "volume": c.volume,
    }


class SupabaseCandleStore:
    """Concrete `CandleStore` backed by Supabase Postgres."""

    def __init__(self, client: Client) -> None:
        self._client = client

    def latest_ts(self, instrument: str, granularity: str) -> datetime | None:
        res = (
            self._client.table("candles")
            .select("ts")
            .eq("instrument", instrument)
            .eq("granularity", granularity)
            .order("ts", desc=True)
            .limit(1)
            .execute()
        )
        if not res.data:
            return None
        ts_str = res.data[0]["ts"]
        # Postgres timestamptz round-trips as RFC3339 (+00:00 suffix).
        if ts_str.endswith("Z"):
            ts_str = ts_str[:-1] + "+00:00"
        return datetime.fromisoformat(ts_str)

    def upsert_candles(self, candles: list[Candle]) -> int:
        if not candles:
            return 0
        rows = [candle_to_row(c) for c in candles]
        self._client.table("candles").upsert(
            rows, on_conflict="instrument,granularity,ts"
        ).execute()
        return len(rows)
