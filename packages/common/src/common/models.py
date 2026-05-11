"""Pydantic v2 models shared across every fx-ai-trader package.

These are the wire types between services. A change here ripples through
the whole system, so prefer adding fields with defaults over renaming.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --- Enums -------------------------------------------------------------------


class Side(str, Enum):
    LONG = "long"
    SHORT = "short"
    FLAT = "flat"


class DecisionStatus(str, Enum):
    PENDING = "pending"
    EXECUTED = "executed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class OrderStatus(str, Enum):
    PENDING = "pending"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


# --- Base config -------------------------------------------------------------


class _Base(BaseModel):
    """Shared model config: parses ISO datetimes, allows Decimal in JSON."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        arbitrary_types_allowed=False,
    )


# --- Market data -------------------------------------------------------------


class Candle(_Base):
    """OHLCV bar for a single instrument at a single timestamp."""

    instrument: str = Field(..., description="OANDA-format pair, e.g. EUR_USD")
    granularity: str = Field(..., description="OANDA granularity, e.g. M5, H1")
    ts: datetime = Field(..., description="Bar open time, UTC")
    o: Decimal
    h: Decimal
    l: Decimal  # noqa: E741 — lowercase L is the standard OHLC name
    c: Decimal
    volume: int = 0


# --- Signals -----------------------------------------------------------------


class Signal(_Base):
    """A single quantitative signal value at a point in time."""

    id: UUID | None = None
    instrument: str
    ts: datetime
    name: str = Field(..., description="e.g. 'ema_cross', 'rsi_14', 'atr_14'")
    value: float
    metadata: dict[str, Any] = Field(default_factory=dict)


# --- LLM analyst memo --------------------------------------------------------


class Memo(_Base):
    """Structured output from the Claude analyst.

    The Claude analyst MUST return JSON that parses into this model. Failure
    to validate twice in a row results in `valid=False` and no downstream
    decision is produced.
    """

    id: UUID | None = None
    ts: datetime | None = None
    instruments: list[str]
    thesis: str = Field(..., min_length=1, max_length=4000)
    conviction: float = Field(
        ..., ge=0.0, le=1.0,
        description="Analyst conviction in [0,1]; the strategy engine uses this for sizing weight",
    )
    bias: Side = Field(
        ...,
        description="Directional bias for the primary instrument: long, short, or flat",
    )
    risk_factors: list[str] = Field(default_factory=list)
    raw_response: dict[str, Any] | None = None
    model: str | None = None
    valid: bool = True


# --- Decisions ---------------------------------------------------------------


class Decision(_Base):
    """A pending trade intent emitted by the strategy engine.

    Decisions are NEVER acted on directly. They're written to the database
    with status=pending. The executor picks them up and routes them through
    the risk-manager, which is the only thing allowed to call the broker.
    """

    id: UUID | None = None
    ts: datetime | None = None
    instrument: str
    side: Side
    size_units: int = Field(
        ...,
        description=(
            "Proposed size in instrument units (e.g. 10000 = 10k of base ccy). "
            "The risk-manager may reduce this based on account state."
        ),
    )
    reason: str = Field(..., min_length=1)
    memo_id: UUID | None = None
    signal_snapshot: dict[str, Any] = Field(default_factory=dict)
    status: DecisionStatus = DecisionStatus.PENDING


# --- Risk check --------------------------------------------------------------


class RiskCheck(_Base):
    """The output of the risk-manager evaluating a Decision.

    A row is written for every decision the risk-manager evaluates,
    regardless of pass/fail. This is the audit trail.
    """

    id: UUID | None = None
    decision_id: UUID
    ts: datetime | None = None
    checks: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Map of check_name -> {passed: bool, value: any, limit: any}. "
            "Examples: daily_loss, max_drawdown, concurrent_positions, sizing."
        ),
    )
    passed: bool
    rejection_reason: str | None = None
    final_size_units: int | None = Field(
        None,
        description="Size after risk-manager adjustments (may be < decision.size_units).",
    )


# --- Orders & fills ----------------------------------------------------------


class Order(_Base):
    id: UUID | None = None
    decision_id: UUID
    ts: datetime | None = None
    broker_order_id: str | None = None
    instrument: str
    side: Side
    units: int
    type: OrderType = OrderType.MARKET
    status: OrderStatus = OrderStatus.PENDING


class Fill(_Base):
    id: UUID | None = None
    order_id: UUID
    ts: datetime
    units: int
    price: Decimal
    commission: Decimal = Decimal("0")


# --- Positions ---------------------------------------------------------------


class Position(_Base):
    id: UUID | None = None
    instrument: str
    opened_ts: datetime
    closed_ts: datetime | None = None
    units: int
    avg_entry_price: Decimal
    avg_exit_price: Decimal | None = None
    realized_pnl: Decimal = Decimal("0")
    unrealized_pnl: Decimal = Decimal("0")


# --- Backtests ---------------------------------------------------------------


class BacktestReport(_Base):
    """Summary metrics produced by a backtest run."""

    sharpe: float | None = None
    sortino: float | None = None
    max_drawdown_pct: float | None = None
    total_return_pct: float | None = None
    win_rate: float | None = None
    n_trades: int = 0
    config: dict[str, Any] = Field(default_factory=dict)
    trades_summary: list[dict[str, Any]] = Field(default_factory=list)
    notes: str | None = None
