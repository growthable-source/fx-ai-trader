"""Shared types, logging, and Supabase wiring for every fx-ai-trader service."""
from common.models import (
    Candle,
    Signal,
    Memo,
    Decision,
    Order,
    Fill,
    Position,
    RiskCheck,
    BacktestReport,
    Side,
    DecisionStatus,
    OrderStatus,
)
from common.logging import configure_logging, get_logger
from common.supabase import get_supabase_client
from common.config import Settings, get_settings

__all__ = [
    # Models
    "Candle",
    "Signal",
    "Memo",
    "Decision",
    "Order",
    "Fill",
    "Position",
    "RiskCheck",
    "BacktestReport",
    "Side",
    "DecisionStatus",
    "OrderStatus",
    # Logging
    "configure_logging",
    "get_logger",
    # Supabase
    "get_supabase_client",
    # Config
    "Settings",
    "get_settings",
]
