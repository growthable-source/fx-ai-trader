"""data-service CLI.

Commands:
    collect     pull the latest candles for the configured pairs
    backfill    pull historical candles (M1 milestone)
"""
from __future__ import annotations

import click

from common import configure_logging, get_logger, get_settings


@click.group()
def cli() -> None:
    """data-service entry point."""
    s = get_settings()
    configure_logging(s.log_level)


@cli.command()
def collect() -> None:
    """Pull the latest M5 candles for every configured pair (stub)."""
    log = get_logger(__name__).bind(service="data-service", command="collect")
    s = get_settings()
    log.info("ran", pairs=s.pairs, granularity=s.candle_granularity, mode=s.trading_mode)


@cli.command()
@click.option("--years", type=int, default=5, help="Years of history to backfill.")
def backfill(years: int) -> None:
    """Backfill historical candles (stub — real impl in M1)."""
    log = get_logger(__name__).bind(service="data-service", command="backfill")
    log.info("ran", years=years)


if __name__ == "__main__":
    cli()
