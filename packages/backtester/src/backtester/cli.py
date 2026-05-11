"""backtester CLI.

Commands:
    run     replay historical candles through a strategy and write a report (M2)
"""
from __future__ import annotations

import click

from common import configure_logging, get_logger, get_settings


@click.group()
def cli() -> None:
    s = get_settings()
    configure_logging(s.log_level)


@cli.command()
@click.option("--strategy", default="buy_and_hold", help="Strategy name to backtest.")
@click.option("--instrument", default="EUR_USD", help="Instrument to backtest.")
def run(strategy: str, instrument: str) -> None:
    """Run a backtest and write a report row (stub)."""
    log = get_logger(__name__).bind(service="backtester", command="run")
    log.info("ran", strategy=strategy, instrument=instrument)


if __name__ == "__main__":
    cli()
