"""Smoke tests for the common package.

These don't hit Supabase or any external service — they just confirm
the shared types and config code parse and instantiate cleanly.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from common.models import (
    Candle,
    Decision,
    DecisionStatus,
    Memo,
    RiskCheck,
    Side,
    Signal,
)


def test_candle_parses_iso_timestamp():
    c = Candle(
        instrument="EUR_USD",
        granularity="M5",
        ts=datetime.now(tz=timezone.utc),
        o=Decimal("1.0850"),
        h=Decimal("1.0855"),
        l=Decimal("1.0848"),
        c=Decimal("1.0853"),
        volume=120,
    )
    assert c.instrument == "EUR_USD"
    assert c.h >= c.l


def test_signal_minimal():
    s = Signal(
        instrument="EUR_USD",
        ts=datetime.now(tz=timezone.utc),
        name="rsi_14",
        value=58.3,
    )
    assert s.metadata == {}


def test_memo_conviction_bounds():
    with pytest.raises(ValueError):
        Memo(
            instruments=["EUR_USD"],
            thesis="x",
            conviction=1.2,  # out of range
            bias=Side.LONG,
        )


def test_decision_defaults_to_pending():
    d = Decision(
        instrument="EUR_USD",
        side=Side.LONG,
        size_units=10000,
        reason="EMA cross + bullish memo",
    )
    assert d.status == DecisionStatus.PENDING


def test_risk_check_records_audit_trail():
    rc = RiskCheck(
        decision_id=uuid4(),
        checks={"daily_loss": {"passed": True, "value": -0.4, "limit": -2.0}},
        passed=True,
        final_size_units=10000,
    )
    assert rc.passed is True
    assert "daily_loss" in rc.checks
