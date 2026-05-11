"""executor CLI.

Commands:
    run     pick up pending Decisions, route through risk-manager, execute (M7)

Refuses to start in live trading mode without an explicit --confirm-live
flag. Paper mode is the default.
"""
from __future__ import annotations

import sys

import click

from common import configure_logging, get_logger, get_settings


@click.group()
def cli() -> None:
    s = get_settings()
    configure_logging(s.log_level)


@cli.command()
@click.option(
    "--confirm-live",
    is_flag=True,
    default=False,
    help="Required to actually place real orders when TRADING_MODE=live.",
)
def run(confirm_live: bool) -> None:
    """Process pending Decisions through the risk manager (stub)."""
    log = get_logger(__name__).bind(service="executor", command="run")
    s = get_settings()

    # Live-mode safety check — refuses without explicit confirmation.
    if s.is_live_trading and not confirm_live:
        log.error(
            "refusing to run in live mode without --confirm-live",
            trading_mode=s.trading_mode,
        )
        click.echo(
            "ERROR: TRADING_MODE=live but --confirm-live not passed. Aborting.",
            err=True,
        )
        sys.exit(2)

    log.info(
        "ran",
        trading_mode=s.trading_mode,
        confirm_live=confirm_live,
        pairs=s.pairs,
    )


if __name__ == "__main__":
    cli()
