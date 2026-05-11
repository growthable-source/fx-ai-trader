"""Seed historical candles into Supabase.

Convenience wrapper around `data_service backfill`. Real implementation
lands in M1 — this stub just confirms the pipe works end to end.

Usage:
    uv run python scripts/seed-historical.py --years 5
"""
from __future__ import annotations

import argparse

from common import configure_logging, get_logger, get_settings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", type=int, default=5)
    args = parser.parse_args()

    s = get_settings()
    configure_logging(s.log_level)
    log = get_logger(__name__).bind(script="seed-historical")
    log.info(
        "stub_invocation",
        years=args.years,
        pairs=s.pairs,
        note="implement in M1 — calls data_service.backfill under the hood",
    )


if __name__ == "__main__":
    main()
