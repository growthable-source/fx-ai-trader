"""Tests for the paginated historical backfill."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx

from data_service.backfill import backfill

from .conftest import (
    FakeCandleStore,
    make_candle_json,
    make_candles_response,
    make_oanda_client,
)


def _candle(time_offset_minutes: int) -> dict:
    base = datetime(2020, 1, 1, tzinfo=timezone.utc)
    ts = base + timedelta(minutes=time_offset_minutes)
    return make_candle_json(ts.isoformat().replace("+00:00", "Z"))


def test_backfill_paginates_until_short_page():
    """Backfill should keep fetching pages until OANDA returns a short one."""
    pages_served = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        pages_served["n"] += 1
        if pages_served["n"] == 1:
            return httpx.Response(
                200,
                json=make_candles_response(
                    [_candle(i * 5) for i in range(3)]
                ),
            )
        # Short page -> stop.
        return httpx.Response(
            200,
            json=make_candles_response([_candle(20)]),
        )

    client = make_oanda_client(handler)
    store = FakeCandleStore()

    results = backfill(
        pairs=["EUR_USD"],
        granularities=["M5"],
        years=1,
        oanda=client,
        store=store,
        page_delay_seconds=0,
        page_size=3,
        sleep=lambda _s: None,
    )

    assert pages_served["n"] == 2
    assert results[0].pages == 2
    assert results[0].fetched == 4
    assert results[0].written == 4


def test_backfill_handles_empty_first_page():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=make_candles_response([]))

    client = make_oanda_client(handler)
    store = FakeCandleStore()

    results = backfill(
        pairs=["EUR_USD"],
        granularities=["M5"],
        years=1,
        oanda=client,
        store=store,
        page_delay_seconds=0,
        sleep=lambda _s: None,
    )

    assert results[0].pages == 0
    assert results[0].written == 0


def test_backfill_runs_every_pair_granularity_combo():
    def handler(request: httpx.Request) -> httpx.Response:
        # Always return a short single-candle page so pagination stops.
        return httpx.Response(
            200,
            json=make_candles_response([_candle(0)]),
        )

    client = make_oanda_client(handler)
    store = FakeCandleStore()

    results = backfill(
        pairs=["EUR_USD", "USD_JPY"],
        granularities=["M5", "H1"],
        years=1,
        oanda=client,
        store=store,
        page_delay_seconds=0,
        sleep=lambda _s: None,
    )

    combos = {(r.instrument, r.granularity) for r in results}
    assert combos == {
        ("EUR_USD", "M5"),
        ("EUR_USD", "H1"),
        ("USD_JPY", "M5"),
        ("USD_JPY", "H1"),
    }


def test_backfill_continues_after_one_combo_fails():
    def handler(request: httpx.Request) -> httpx.Response:
        if "EUR_USD" in str(request.url):
            return httpx.Response(401, text="bad token")
        return httpx.Response(
            200,
            json=make_candles_response([_candle(0)]),
        )

    client = make_oanda_client(handler)
    store = FakeCandleStore()

    results = backfill(
        pairs=["EUR_USD", "USD_JPY"],
        granularities=["M5"],
        years=1,
        oanda=client,
        store=store,
        page_delay_seconds=0,
        sleep=lambda _s: None,
    )

    by_pair = {r.instrument: r for r in results}
    assert by_pair["EUR_USD"].written == 0
    assert by_pair["USD_JPY"].written == 1
