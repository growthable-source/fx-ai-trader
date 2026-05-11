"""data-service CLI.

Commands:
    collect     pull the latest candles for the configured pairs
    backfill    pull historical candles (5 years of M5 + H1 by default)
"""
from __future__ import annotations

import click

from common import configure_logging, get_logger, get_settings, get_supabase_client

from .backfill import backfill as run_backfill
from .collect import collect as run_collect
from .oanda import OandaClient
from .store import SupabaseCandleStore


@click.group()
def cli() -> None:
    """data-service entry point."""
    s = get_settings()
    configure_logging(s.log_level)


@cli.command()
def collect() -> None:
    """Pull the latest candles for every configured pair and upsert."""
    s = get_settings()
    log = get_logger(__name__).bind(service="data-service", command="collect")
    store = SupabaseCandleStore(get_supabase_client())
    with OandaClient(s.oanda_api_key, s.oanda_env) as oanda:
        results = run_collect(
            pairs=s.pairs,
            granularity=s.candle_granularity,
            oanda=oanda,
            store=store,
            log=log,
        )
    total_written = sum(r.written for r in results)
    log.info("ran", pairs=len(s.pairs), written=total_written)


@cli.command()
@click.option("--years", type=int, default=5, help="Years of history to backfill.")
@click.option(
    "--granularities",
    default="M5,H1",
    help="Comma-separated list of OANDA granularities (e.g. M5,H1).",
)
@click.option(
    "--pairs",
    default=None,
    help="Comma-separated list of pairs. Defaults to PAIRS from env.",
)
def backfill(years: int, granularities: str, pairs: str | None) -> None:
    """Backfill historical candles for every configured pair."""
    s = get_settings()
    log = get_logger(__name__).bind(service="data-service", command="backfill")
    pair_list = (
        [p.strip() for p in pairs.split(",") if p.strip()]
        if pairs
        else s.pairs
    )
    gran_list = [g.strip() for g in granularities.split(",") if g.strip()]

    store = SupabaseCandleStore(get_supabase_client())
    with OandaClient(s.oanda_api_key, s.oanda_env) as oanda:
        results = run_backfill(
            pairs=pair_list,
            granularities=gran_list,
            years=years,
            oanda=oanda,
            store=store,
            log=log,
        )
    total_written = sum(r.written for r in results)
    log.info(
        "ran",
        pairs=len(pair_list),
        granularities=gran_list,
        years=years,
        written=total_written,
    )


if __name__ == "__main__":
    cli()
