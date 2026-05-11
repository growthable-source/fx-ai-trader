"""Tests for the OANDA HTTP client."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import httpx
import pytest

from data_service.oanda import (
    GRANULARITY_DELTA,
    OandaError,
    _parse_oanda_time,
)

from .conftest import (
    make_candle_json,
    make_candles_response,
    make_oanda_client,
)


def test_parse_oanda_time_truncates_nanoseconds():
    ts = _parse_oanda_time("2024-01-01T00:00:00.123456789Z")
    assert ts == datetime(2024, 1, 1, 0, 0, 0, 123456, tzinfo=timezone.utc)


def test_parse_oanda_time_without_fraction():
    ts = _parse_oanda_time("2024-01-01T00:00:00Z")
    assert ts == datetime(2024, 1, 1, tzinfo=timezone.utc)


def test_candles_parses_mid_prices():
    def handler(request: httpx.Request) -> httpx.Response:
        assert "EUR_USD" in str(request.url)
        return httpx.Response(
            200,
            json=make_candles_response(
                [
                    make_candle_json("2024-01-01T00:00:00.000000000Z"),
                    make_candle_json(
                        "2024-01-01T00:05:00.000000000Z",
                        o="1.10005",
                        h="1.10020",
                        l="1.10000",
                        c="1.10015",
                        volume=150,
                    ),
                ]
            ),
        )

    client = make_oanda_client(handler)
    candles = client.candles("EUR_USD", "M5", count=2)

    assert len(candles) == 2
    assert candles[0].instrument == "EUR_USD"
    assert candles[0].granularity == "M5"
    assert candles[0].o == Decimal("1.10000")
    assert candles[0].h == Decimal("1.10010")
    assert candles[1].volume == 150


def test_candles_skips_incomplete_by_default():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=make_candles_response(
                [
                    make_candle_json("2024-01-01T00:00:00Z", complete=True),
                    make_candle_json("2024-01-01T00:05:00Z", complete=False),
                ]
            ),
        )

    client = make_oanda_client(handler)
    candles = client.candles("EUR_USD", "M5", count=2)
    assert len(candles) == 1
    assert candles[0].ts == datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)


def test_candles_include_incomplete_when_requested():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=make_candles_response(
                [
                    make_candle_json("2024-01-01T00:00:00Z", complete=True),
                    make_candle_json("2024-01-01T00:05:00Z", complete=False),
                ]
            ),
        )

    client = make_oanda_client(handler)
    candles = client.candles("EUR_USD", "M5", count=2, include_incomplete=True)
    assert len(candles) == 2


def test_candles_retries_on_429(monkeypatch):
    # No-op the tenacity exponential wait so the test isn't slow.
    import tenacity

    monkeypatch.setattr(tenacity.nap, "sleep", lambda *_a, **_kw: None)

    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(429, text="rate limited")
        return httpx.Response(
            200,
            json=make_candles_response(
                [make_candle_json("2024-01-01T00:00:00Z")]
            ),
        )

    client = make_oanda_client(handler)
    candles = client.candles("EUR_USD", "M5", count=1)
    assert calls["n"] == 3
    assert len(candles) == 1


def test_candles_retries_on_5xx(monkeypatch):
    import tenacity

    monkeypatch.setattr(tenacity.nap, "sleep", lambda *_a, **_kw: None)

    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] < 2:
            return httpx.Response(503, text="oanda down")
        return httpx.Response(
            200,
            json=make_candles_response(
                [make_candle_json("2024-01-01T00:00:00Z")]
            ),
        )

    client = make_oanda_client(handler)
    candles = client.candles("EUR_USD", "M5", count=1)
    assert calls["n"] == 2
    assert len(candles) == 1


def test_candles_raises_on_4xx_non_429():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="unauthorized")

    client = make_oanda_client(handler)
    with pytest.raises(OandaError):
        client.candles("EUR_USD", "M5", count=1)


def test_candles_rejects_oversized_count():
    client = make_oanda_client(lambda r: httpx.Response(200, json={"candles": []}))
    with pytest.raises(ValueError):
        client.candles("EUR_USD", "M5", count=5001)


def test_candles_paginated_stops_on_short_page(monkeypatch):
    """Pagination ends as soon as a page returns fewer than `page_size` bars."""
    pages_served = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        pages_served["n"] += 1
        if pages_served["n"] == 1:
            return httpx.Response(
                200,
                json=make_candles_response(
                    [
                        make_candle_json("2024-01-01T00:00:00Z"),
                        make_candle_json("2024-01-01T00:05:00Z"),
                    ]
                ),
            )
        # Page 2: short page -> generator should stop.
        return httpx.Response(
            200,
            json=make_candles_response(
                [make_candle_json("2024-01-01T00:10:00Z")]
            ),
        )

    client = make_oanda_client(handler)
    pages = list(
        client.candles_paginated(
            "EUR_USD",
            "M5",
            start=datetime(2024, 1, 1, tzinfo=timezone.utc),
            page_size=2,
        )
    )

    assert pages_served["n"] == 2
    assert len(pages) == 2
    assert len(pages[0]) == 2
    assert len(pages[1]) == 1


def test_granularity_delta_covers_common_granularities():
    assert GRANULARITY_DELTA["M5"].total_seconds() == 300
    assert GRANULARITY_DELTA["H1"].total_seconds() == 3600
    assert GRANULARITY_DELTA["D"].days == 1
