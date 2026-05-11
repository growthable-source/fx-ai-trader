"""strategy-engine CLI.

Commands:
    decide      combine signals + memo into a Decision row (M5)

This package's pyproject.toml has NO dependency on `executor`. That's
intentional — the strategy engine should not be able to place orders.
The risk-manager is the only path to the broker.
"""
from __future__ import annotations

import click

from common import configure_logging, get_logger, get_settings


@click.group()
def cli() -> None:
    s = get_settings()
    configure_logging(s.log_level)


@cli.command()
def decide() -> None:
    """Emit pending Decisions for instruments where signals + memo align (stub)."""
    log = get_logger(__name__).bind(service="strategy-engine", command="decide")
    s = get_settings()
    log.info("ran", pairs=s.pairs)


if __name__ == "__main__":
    cli()
