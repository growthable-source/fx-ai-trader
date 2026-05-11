# Milestones

Build these in order. Each is its own Claude Code session. Don't skip ahead —
each layer depends on the one below it being trustworthy.

---

## M0 — Scaffold ✅

The skeleton in this repo. All packages stubbed, common implemented,
Supabase schema migration ready, Render deploy config in place.

**Done when:** all five Render cron jobs report a successful run with
"ran <command>" in their logs, and the dashboard web service on Render
shows the placeholder page.

---

## M1 — data-service: real OANDA candles into Supabase

Implement `data_service collect` to pull the latest M5 candles for every
configured pair from OANDA practice and upsert them into the `candles`
table. Add `data_service backfill` for historical seeding (5 years of M5
+ H1 candles, paginated and rate-limit-aware).

**Done when:**
- The Render cron job runs every 5 minutes and writes new rows
- Backfill script populates 5 years of history without rate-limit errors
- Tests pass with a mocked OANDA client

---

## M2 — backtester: dummy strategy through stored data

Implement `backtester run`. Reads candles from Supabase, runs a buy-and-hold
EUR/USD strategy, writes a row to `backtest_runs` with Sharpe, max drawdown,
win rate, and a summary of trades. Add walk-forward and out-of-sample split
helpers as utilities — don't wire to a real strategy yet.

**Done when:** A `backtest_runs` row appears with non-zero metrics and a
sensible report payload.

---

## M3 — signal-service: three starter signals

Implement `signal_service compute`. Three indicators to start:

- **EMA cross** (fast/slow exponential moving average crossover)
- **RSI** (14-period relative strength index)
- **ATR** (14-period average true range — for sizing later)

Use `pandas-ta` or hand-rolled. Avoid the C `ta-lib` library — it's painful
to compile on Render.

**Done when:** Each pair gets fresh signal rows in the `signals` table on
every 5-minute cycle.

---

## M4 — claude-analyst: structured memo with fail-closed

Implement `claude_analyst analyze`. For each instrument:

1. Read the most recent signal snapshot.
2. Read recent news (or skip if no news API key).
3. Call Claude with a system prompt designed for an investment-bank-style
   analyst memo. Output MUST be JSON matching the `Memo` Pydantic schema.
4. If JSON validation fails, retry once with a stricter instruction.
5. If second attempt fails, log and write nothing (`valid=false`). Do not
   write a partial memo.

**Done when:** Memos appear in the `memos` table once an hour with valid
JSON structure. Failed validations are logged and produce no row.

---

## M5 — strategy-engine: combine signals + memo → Decision

Implement `strategy_engine decide`. For each instrument with a recent
valid memo, combine quantitative signals with the memo's conviction score
and produce a `Decision` row with status `pending`.

This package's `pyproject.toml` has NO dependency on `executor` — it
physically cannot place orders.

**Done when:** Pending decisions appear in the `decisions` table when
both signals and a fresh memo agree, and don't appear when they disagree.

---

## M6 — risk-manager: the gatekeeper

Implement the risk-manager library. `validate_and_execute(decision)`:

1. Check daily P&L vs `MAX_DAILY_LOSS_PCT` — reject if breached
2. Check drawdown vs configured max
3. Check concurrent open positions vs `MAX_CONCURRENT_POSITIONS`
4. Compute position size from ATR + `MAX_POSITION_PCT` + account balance
5. Write a `risk_checks` row regardless of outcome
6. If passed, call `executor._place_order()`; otherwise update the decision
   to `rejected` with a reason

Tests are non-negotiable here. This is the package that prevents losses
when a strategy decides to go bananas.

**Done when:** Rejected decisions get logged with reasons; passed decisions
write `risk_checks` rows and reach the executor.

---

## M7 — executor: paper mode + OANDA live behind a flag

Implement `executor run`. Reads pending decisions, calls
`risk_manager.validate_and_execute()` for each.

Two implementations behind a single interface:
- **Paper:** simulates fills at the next candle's open price, with realistic
  slippage and commission.
- **Live OANDA:** uses the v20 API. Refuses to start unless BOTH
  `TRADING_MODE=live` AND `--confirm-live` are set.

Writes `orders` and `fills` rows. Updates `positions` and `daily_pnl`.

**Done when:** Paper mode produces realistic fills end-to-end. Live mode
can place a 1-unit test order on OANDA practice and reconcile it.

---

## M8 — dashboard

Real UI. Pages:
- **Overview** — account balance, daily P&L, open positions, drawdown
- **Decisions** — recent decisions with their memo + risk check + outcome
- **Memos** — Claude's recent analyst memos with conviction scores
- **Backtests** — list of backtest runs with metrics

Server components reading Supabase directly. No business logic in the
dashboard — it's a window into the database.

**Done when:** You can answer "what's the system doing right now?"
without SSHing into anything.

---

## M9 — paper trade for 1–3 months

This is not a coding milestone. This is the discipline milestone.

Run the system in paper mode. Watch its decisions. Re-tune signals.
Find the failure modes (there will be many). Adjust risk limits. Don't
add live capital until you've seen at least one full market regime
(e.g., a Fed decision week, a CPI release, an unexpected geopolitical
event) and the system behaved sensibly.

**Done when:** You have at least 30 days of paper trading where the system
ran unattended, took trades, and the P&L curve doesn't make you wince.
