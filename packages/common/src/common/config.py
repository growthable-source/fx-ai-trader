"""Environment-driven settings for fx-ai-trader.

All env access goes through `get_settings()`. This makes it easy to mock in
tests, and surfaces missing-variable errors at startup rather than mid-flight.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

from dotenv import load_dotenv


def _split_csv(raw: str) -> list[str]:
    return [x.strip() for x in raw.split(",") if x.strip()]


@dataclass(frozen=True)
class Settings:
    """Snapshot of configuration. Immutable — re-call get_settings() to refresh."""

    # Supabase
    supabase_url: str
    supabase_service_role_key: str

    # OANDA
    oanda_api_key: str
    oanda_account_id: str
    oanda_env: str  # "practice" | "live"

    # Anthropic
    anthropic_api_key: str
    claude_model: str

    # Optional data sources
    fred_api_key: str | None
    news_api_key: str | None

    # Trading config
    trading_mode: str  # "paper" | "live"
    pairs: list[str] = field(default_factory=list)
    candle_granularity: str = "M5"
    max_daily_loss_pct: float = 2.0
    max_position_pct: float = 1.0
    max_concurrent_positions: int = 3
    account_currency: str = "AUD"

    # Logging
    log_level: str = "INFO"

    @property
    def is_live_trading(self) -> bool:
        return self.trading_mode.lower() == "live"

    @property
    def is_paper_trading(self) -> bool:
        return not self.is_live_trading


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load .env (if present) and return a Settings snapshot.

    Raises:
        RuntimeError: if a required environment variable is missing.
    """
    load_dotenv()

    def _required(key: str) -> str:
        val = os.getenv(key)
        if not val:
            raise RuntimeError(
                f"Required environment variable {key!r} is missing. "
                "See .env.example for the full list."
            )
        return val

    return Settings(
        supabase_url=_required("SUPABASE_URL"),
        supabase_service_role_key=_required("SUPABASE_SERVICE_ROLE_KEY"),
        oanda_api_key=_required("OANDA_API_KEY"),
        oanda_account_id=_required("OANDA_ACCOUNT_ID"),
        oanda_env=os.getenv("OANDA_ENV", "practice"),
        anthropic_api_key=_required("ANTHROPIC_API_KEY"),
        claude_model=os.getenv("CLAUDE_MODEL", "claude-opus-4-5"),
        fred_api_key=os.getenv("FRED_API_KEY") or None,
        news_api_key=os.getenv("NEWS_API_KEY") or None,
        trading_mode=os.getenv("TRADING_MODE", "paper"),
        pairs=_split_csv(os.getenv("PAIRS", "EUR_USD,USD_JPY,GBP_USD,AUD_USD,USD_CHF")),
        candle_granularity=os.getenv("CANDLE_GRANULARITY", "M5"),
        max_daily_loss_pct=float(os.getenv("MAX_DAILY_LOSS_PCT", "2.0")),
        max_position_pct=float(os.getenv("MAX_POSITION_PCT", "1.0")),
        max_concurrent_positions=int(os.getenv("MAX_CONCURRENT_POSITIONS", "3")),
        account_currency=os.getenv("ACCOUNT_CURRENCY", "AUD"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
    )
