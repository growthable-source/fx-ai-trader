"""claude-analyst CLI.

Commands:
    analyze     read latest signals + news, call Claude, write a memo (M4)
"""
from __future__ import annotations

import click

from common import configure_logging, get_logger, get_settings


@click.group()
def cli() -> None:
    s = get_settings()
    configure_logging(s.log_level)


@cli.command()
def analyze() -> None:
    """Produce a Claude-authored analyst memo (stub)."""
    log = get_logger(__name__).bind(service="claude-analyst", command="analyze")
    s = get_settings()
    log.info("ran", model=s.claude_model, pairs=s.pairs)


if __name__ == "__main__":
    cli()
