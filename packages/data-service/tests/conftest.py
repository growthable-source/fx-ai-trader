"""Shared fixtures for data-service tests.

The fixtures here build an `OandaClient` backed by `httpx.MockTransport` so
no real HTTP traffic ever leaves the test process, plus an in-memory
`CandleStore` so we never need Supabase to test orchestration logic.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

import httpx
import pytest

from common.models import Candle
from data_service.oanda import OandaClient


# --- Fake store -------------------------------------------------------------


class FakeCandleStore:
    """In-memory CandleStore — same shape as SupabaseCandleStore."""

    def __init__(self) -> None:
        self.rows: dict[tuple[str, str, datetime], Candle] = {}
        self.upsert_calls: list[list[Candle]] = []

    def latest_ts(self, instrument: str, granularity: str) -> datetime | None:
        matching = [
            ts for (i, g, ts) in self.rows if i == instrument and g == granularity
        ]
        return max(matching) if matching else None

    def upsert_candles(self, candles: list[Candle]) -> int:
        self.upsert_calls.append(candles)
        for c in candles:
            self.rows[(c.instrument, c.granularity, c.ts)] = c
        return len(candles)


@pytest.fixture
def fake_store() -> FakeCandleStore:
    return FakeCandleStore()


# --- Mock OANDA HTTP --------------------------------------------------------


Handler = Callable[[httpx.Request], httpx.Response]


def make_oanda_client(handler: Handler) -> OandaClient:
    """Build an OandaClient whose underlying httpx hits the given handler."""
    transport = httpx.MockTransport(handler)
    http_client = httpx.Client(transport=transport)
    return OandaClient(api_key="test-key", env="practice", client=http_client)


def make_candle_json(
    time_iso: str,
    *,
    o: str = "1.10000",
    h: str = "1.10010",
    l: str = "1.09990",
    c: str = "1.10005",
    volume: int = 100,
    complete: bool = True,
) -> dict[str, Any]:
    """Build a single candle dict in the shape OANDA's API returns."""
    return {
        "complete": complete,
        "volume": volume,
        "time": time_iso,
        "mid": {"o": o, "h": h, "l": l, "c": c},
    }


def make_candles_response(candles: list[dict]) -> dict:
    return {"instrument": "EUR_USD", "granularity": "M5", "candles": candles}
