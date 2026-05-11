#!/usr/bin/env bash
# Run a single cycle of every Python service, locally, against your dev
# Supabase project. Useful for verifying env wiring before deploying.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> data-service collect"
uv run python -m data_service.cli collect

echo "==> signal-service compute"
uv run python -m signal_service.cli compute

echo "==> claude-analyst analyze"
uv run python -m claude_analyst.cli analyze

echo "==> strategy-engine decide"
uv run python -m strategy_engine.cli decide

echo "==> executor run (paper mode)"
uv run python -m executor.cli run

echo "==> all services completed"
