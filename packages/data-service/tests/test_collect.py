"""Tests for the incremental collect orchestrator."""
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from data_service.collect import COLD_START_BARS, collect

from .conftest import (
    FakeCandleStore,
    make_candle_json,
    make_candles_response,
    make_oanda_client,
)


def test_collect_uses_default_lookback_when_store_empty():
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(
            200,
            json=make_candles_response(
                [make_candle_json("2024-01-01T00:00:00Z")]
            ),
        )

    client = make_oanda_client(handler)
    store = FakeCandleStore()

    results = collect(
        pairs=["EUR_USD"],
        granularity="M5",
        oanda=client,
        store=store,
    )

    # Cold start should ask for COLD_START_BARS and NOT pass a `from` cursor.
    assert captured["params"].get("count") == str(COLD_START_BARS)
    assert "from" not in captured["params"]
    assert len(store.rows) == 1
    assert results[0].fetched == 1
    assert results[0].written == 1


def test_collect_uses_latest_ts_when_store_populated():
    """If we already have data, collect should request from the next bar."""
    captured: dict = {}

    existing_ts = datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)

    def handler(request: httpx.Request) -> httpx.Response:
        captured["params"] = dict(request.url.params)
        return httpx.Response(
            200,
            json=make_candles_response(
                [make_candle_json("2024-01-01T00:10:00Z")]
            ),
        )

    client = make_oanda_client(handler)
    store = FakeCandleStore()
    # Pre-seed a candle so latest_ts returns something.
    from common.models import Candle
    from decimal import Decimal

    store.rows[("EUR_USD", "M5", existing_ts)] = Candle(
        instrument="EUR_USD",
        granularity="M5",
        ts=existing_ts,
        o=Decimal("1"),
        h=Decimal("1"),
        l=Decimal("1"),
        c=Decimal("1"),
        volume=0,
    )

    collect(
        pairs=["EUR_USD"],
        granularity="M5",
        oanda=client,
        store=store,
    )

    # Should pass from = latest_ts + 5 minutes (one M5 bar).
    assert captured["params"].get("from") == "2024-01-01T00:05:00Z"


def test_collect_continues_after_per_pair_failure():
    """A 401 for one pair should not abort the run for the other."""

    def handler(request: httpx.Request) -> httpx.Response:
        if "EUR_USD" in str(request.url):
            return httpx.Response(401, text="unauthorized")
        return httpx.Response(
            200,
            json=make_candles_response(
                [make_candle_json("2024-01-01T00:00:00Z")]
            ),
        )

    client = make_oanda_client(handler)
    store = FakeCandleStore()

    results = collect(
        pairs=["EUR_USD", "USD_JPY"],
        granularity="M5",
        oanda=client,
        store=store,
    )

    assert len(results) == 2
    eur = next(r for r in results if r.instrument == "EUR_USD")
    jpy = next(r for r in results if r.instrument == "USD_JPY")
    assert eur.written == 0
    assert jpy.written == 1


def test_collect_writes_via_store_upsert():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=make_candles_response(
                [
                    make_candle_json("2024-01-01T00:00:00Z"),
                    make_candle_json("2024-01-01T00:05:00Z"),
                ]
            ),
        )

    client = make_oanda_client(handler)
    store = FakeCandleStore()

    collect(
        pairs=["EUR_USD"],
        granularity="M5",
        oanda=client,
        store=store,
    )

    assert len(store.upsert_calls) == 1
    assert len(store.upsert_calls[0]) == 2
