"""signal-service CLI.

Commands:
    compute     compute the configured signals across all pairs (M3 milestone)
"""
from __future__ import annotations

import click

from common import configure_logging, get_logger, get_settings


@click.group()
def cli() -> None:
    s = get_settings()
    configure_logging(s.log_level)


@cli.command()
def compute() -> None:
    """Compute technical signals for the configured pairs (stub)."""
    log = get_logger(__name__).bind(service="signal-service", command="compute")
    s = get_settings()
    log.info("ran", pairs=s.pairs)


if __name__ == "__main__":
    cli()
