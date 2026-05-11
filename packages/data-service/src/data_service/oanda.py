"""Thin OANDA v20 REST client — candles endpoint only.

We don't wrap the broker SDK; we hit the JSON API directly with httpx. The
surface we need from OANDA in M1 is tiny: pull historical OHLCV candles for
a given instrument + granularity, with retry on 429 / 5xx.

Live trading lives in the executor (M7) and goes through a different code
path. This module never places orders.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Iterator

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from common.models import Candle


# OANDA v20 base URLs. Practice is the default for everything pre-M9.
_BASE_URLS = {
    "practice": "https://api-fxpractice.oanda.com",
    "live": "https://api-fxtrade.oanda.com",
}

# OANDA's hard per-request candle cap is 5000.
MAX_CANDLES_PER_REQUEST = 5000

# Bar-width lookup. Used to advance the `from` cursor when paginating, and to
# step past the last stored candle when doing an incremental collect.
GRANULARITY_DELTA: dict[str, timedelta] = {
    "S5": timedelta(seconds=5),
    "S10": timedelta(seconds=10),
    "S15": timedelta(seconds=15),
    "S30": timedelta(seconds=30),
    "M1": timedelta(minutes=1),
    "M2": timedelta(minutes=2),
    "M4": timedelta(minutes=4),
    "M5": timedelta(minutes=5),
    "M10": timedelta(minutes=10),
    "M15": timedelta(minutes=15),
    "M30": timedelta(minutes=30),
    "H1": timedelta(hours=1),
    "H2": timedelta(hours=2),
    "H3": timedelta(hours=3),
    "H4": timedelta(hours=4),
    "H6": timedelta(hours=6),
    "H8": timedelta(hours=8),
    "H12": timedelta(hours=12),
    "D": timedelta(days=1),
    "W": timedelta(weeks=1),
}


class OandaError(RuntimeError):
    """Non-retryable OANDA API error (4xx other than 429)."""


class _RetryableHTTPError(Exception):
    """Internal — raised on 429 / 5xx so tenacity can retry."""


def _parse_oanda_time(s: str) -> datetime:
    """OANDA returns RFC3339 with nanosecond precision; Python only supports
    microseconds. Truncate the fractional component and parse."""
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    if "." in s:
        head, rest = s.split(".", 1)
        # rest looks like "123456789+00:00"
        if "+" in rest:
            frac, tz = rest.split("+", 1)
            frac = frac[:6]
            s = f"{head}.{frac}+{tz}"
        elif "-" in rest:
            frac, tz = rest.split("-", 1)
            frac = frac[:6]
            s = f"{head}.{frac}-{tz}"
        else:
            s = f"{head}.{rest[:6]}"
    return datetime.fromisoformat(s)


def _format_oanda_time(ts: datetime) -> str:
    """Render a datetime as RFC3339 with a 'Z' suffix, which OANDA accepts."""
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    else:
        ts = ts.astimezone(timezone.utc)
    return ts.isoformat().replace("+00:00", "Z")


class OandaClient:
    """Minimal OANDA v20 client for fetching candles."""

    def __init__(
        self,
        api_key: str,
        env: str = "practice",
        *,
        client: httpx.Client | None = None,
        timeout: float = 30.0,
    ) -> None:
        if env not in _BASE_URLS:
            raise ValueError(f"Unknown OANDA env {env!r}; expected 'practice' or 'live'")
        self._base_url = _BASE_URLS[env]
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept-Datetime-Format": "RFC3339",
            "Content-Type": "application/json",
        }
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "OandaClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- Public API ---------------------------------------------------------

    def candles(
        self,
        instrument: str,
        granularity: str,
        *,
        count: int | None = None,
        from_ts: datetime | None = None,
        to_ts: datetime | None = None,
        price: str = "M",
        include_incomplete: bool = False,
    ) -> list[Candle]:
        """Fetch one page of candles for `instrument` at `granularity`.

        Incomplete (still-forming) bars are filtered out by default so the
        caller never has to deal with a half-written candle. Set
        `include_incomplete=True` if you genuinely need the live bar.
        """
        params: dict[str, str | int] = {"granularity": granularity, "price": price}
        if count is not None:
            if count > MAX_CANDLES_PER_REQUEST:
                raise ValueError(
                    f"count={count} exceeds OANDA's max of {MAX_CANDLES_PER_REQUEST}"
                )
            params["count"] = count
        if from_ts is not None:
            params["from"] = _format_oanda_time(from_ts)
        if to_ts is not None:
            params["to"] = _format_oanda_time(to_ts)

        payload = self._get(f"/v3/instruments/{instrument}/candles", params)
        raw_candles = payload.get("candles", [])

        out: list[Candle] = []
        for raw in raw_candles:
            if not include_incomplete and not raw.get("complete", False):
                continue
            mid = raw.get("mid") or raw.get("bid") or raw.get("ask")
            if mid is None:
                continue
            out.append(
                Candle(
                    instrument=instrument,
                    granularity=granularity,
                    ts=_parse_oanda_time(raw["time"]),
                    o=Decimal(mid["o"]),
                    h=Decimal(mid["h"]),
                    l=Decimal(mid["l"]),
                    c=Decimal(mid["c"]),
                    volume=int(raw.get("volume", 0)),
                )
            )
        return out

    def candles_paginated(
        self,
        instrument: str,
        granularity: str,
        *,
        start: datetime,
        end: datetime | None = None,
        page_size: int = MAX_CANDLES_PER_REQUEST,
    ) -> Iterator[list[Candle]]:
        """Yield consecutive pages of candles from `start` forward.

        Stops when a page comes back shorter than `page_size` (i.e. we've
        caught up to the present, or to `end` if provided).
        """
        if granularity not in GRANULARITY_DELTA:
            raise ValueError(f"Unknown granularity {granularity!r}")
        delta = GRANULARITY_DELTA[granularity]
        cursor = start

        while True:
            page = self.candles(
                instrument,
                granularity,
                from_ts=cursor,
                to_ts=end,
                count=page_size,
            )
            if not page:
                return
            yield page
            if len(page) < page_size:
                return
            cursor = page[-1].ts + delta
            if end is not None and cursor >= end:
                return

    # -- Internals ----------------------------------------------------------

    @retry(
        retry=retry_if_exception_type(
            (_RetryableHTTPError, httpx.TransportError, httpx.TimeoutException)
        ),
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=10),
        reraise=True,
    )
    def _get(self, path: str, params: dict[str, str | int]) -> dict:
        resp = self._client.get(
            self._base_url + path,
            params=params,
            headers=self._headers,
        )
        if resp.status_code == 429 or resp.status_code >= 500:
            raise _RetryableHTTPError(
                f"OANDA {resp.status_code} on {path}: {resp.text[:200]}"
            )
        if resp.status_code >= 400:
            raise OandaError(
                f"OANDA {resp.status_code} on {path}: {resp.text[:200]}"
            )
        return resp.json()
