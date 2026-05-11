# fx-ai-trader

AI-assisted FX trading research platform. Cloud-native, no Docker.

> ⚠️ **This is research software, not financial advice.** FX trading with
> leverage can lose more than your deposit. Paper trade for months before
> risking real money. If you ever manage anyone else's funds in Australia,
> you need an AFSL.

## What this is

A monorepo that ingests FX market data, runs technical signals, has Claude
write an analyst memo, produces a trade decision, validates it through a
risk manager, and (eventually) executes through OANDA. Five Python services
run as Render cron jobs; a Next.js dashboard runs as a Render web service;
everything shares state through Supabase Postgres.

```
                ┌──────────────────────────────────────────┐
   OANDA  ───►  │ data-service     (every 5m)              │ ──► Supabase
                │ signal-service   (every 5m, +1m offset)  │ ──► Supabase
   Claude ───►  │ claude-analyst   (every hour)            │ ──► Supabase
                │ strategy-engine  (every hour, +5m)       │ ──► Supabase
                │ executor         (every hour, +10m) ─► risk-manager ─► OANDA
                │ dashboard        (Next.js web service)   │ ◄── Supabase
                └──────────────────────────────────────────┘
                          all six hosted on Render
```

## Repository layout

```
fx-ai-trader/
├── packages/
│   ├── common/              # Pydantic models, logging, Supabase client
│   ├── data-service/        # CLI: pull candles + news + macro
│   ├── signal-service/      # CLI: compute technical signals
│   ├── claude-analyst/      # CLI: call Claude, validate JSON memo
│   ├── strategy-engine/     # CLI: signals + memo → Decision
│   ├── risk-manager/        # Library: gatekeeper, sizing, limits
│   ├── executor/            # CLI: paper / OANDA, only via risk-manager
│   └── backtester/          # CLI: replay history through the pipeline
├── dashboard/               # Next.js 15 + Tailwind + shadcn/ui
├── infra/supabase/migrations/
├── scripts/
├── render.yaml
├── pyproject.toml           # uv workspace
├── .env.example
└── MILESTONES.md
```

## Prerequisites

You need accounts for:

- **Supabase** — free tier is plenty for v1. Note the project URL,
  `service_role` key (for server-side Python), and `anon` key (for the
  dashboard).
- **OANDA** — free practice account at oanda.com. Generate a personal
  access token from the developer portal.
- **Anthropic** — get an API key at console.anthropic.com.
- **Render** — hosts everything. Free tier covers the dashboard; cron jobs
  are on the Starter plan.
- **GitHub** — Render deploys from here.

Optional: FRED API key (free), a news API key (NewsAPI / Benzinga).

Local tooling:

- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/) — `curl -LsSf https://astral.sh/uv/install.sh | sh`
- Node 20+
- Supabase CLI — `npm install -g supabase` (optional, for local migrations)

## First-time setup

1. Clone the repo and copy env:
   ```sh
   cp .env.example .env
   # fill in the values
   ```

2. Install Python deps from the workspace root:
   ```sh
   uv sync
   ```

3. Apply the database migration. Two options:
   - Paste `infra/supabase/migrations/0001_init.sql` into the Supabase SQL editor, OR
   - `supabase link --project-ref <ref> && supabase db push`

4. Install dashboard deps:
   ```sh
   cd dashboard && npm install
   ```

5. Run a single service locally to verify env wiring:
   ```sh
   uv run python -m data_service.cli collect
   ```

## Deploying

### Supabase
- Run the migration in `infra/supabase/migrations/0001_init.sql`.
- RLS is intentionally disabled on all tables for now (see migration). Lock
  it down before exposing the dashboard to anyone but you.

### Render
- Connect the GitHub repo. Render reads `render.yaml` and provisions all
  six services automatically: five Python cron jobs plus the dashboard
  web service.
- In the Render dashboard, create an **Environment Group** called
  `fx-ai-trader` containing every variable from `.env.example` (including
  the `NEXT_PUBLIC_*` ones — the dashboard reads them from the same group).
- The env group is auto-linked to all six services via `render.yaml`.
- Verify all five cron jobs run their stub once and exit cleanly. You
  should see `{"event":"ran","service":"...","command":"..."}` log lines
  and no errors.
- Verify the dashboard web service builds and serves the placeholder page
  at the URL Render assigns it.

## Milestones

See [`MILESTONES.md`](./MILESTONES.md). Build them in order, one Claude
Code session per milestone. Don't skip ahead.

## Safety architecture

A few things that look like they're documentation but are actually enforced
in code — don't undo them without thinking carefully:

- **Strategy engine cannot import the executor.** Its `pyproject.toml`
  has no dependency on the `executor` package. The only path from
  decision → broker is through `risk_manager.validate_and_execute()`.
- **Executor's order-placement function is `_place_order` (underscored).**
  Calling it directly from anywhere except `risk_manager` will pass linting
  but is a code smell — code review yourself accordingly.
- **`TRADING_MODE=live` is not enough.** The executor CLI also requires
  `--confirm-live` at runtime. This is deliberate friction.
- **Claude analyst fails closed.** If JSON validation fails twice, no memo
  is written, so no decision is produced, so no order can be placed.

## License & disclaimer

This is personal research code. No warranty, no fitness-for-purpose. Trading
FX with leverage can result in losses exceeding your deposit. The author
is not a financial advisor and nothing in this repository is financial advice.
