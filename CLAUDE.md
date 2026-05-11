# CLAUDE.md — Working agreement for Claude Code on fx-ai-trader

This file is auto-loaded by Claude Code at the start of every session.
Read it before doing anything else.

---

## 1. Who I am, what this is

I'm Ryan. I am **not a developer**. I run a GoHighLevel reseller business
(Growthable) and I'm building this trading research platform on the side.
I read code well enough to spot lies but I can't write it from scratch.

`fx-ai-trader` is a personal AI-assisted FX trading research platform.
Six services on Render, Supabase Postgres, Anthropic Claude as the analyst,
OANDA as the broker. Full architecture lives in `README.md`. Build order
lives in `MILESTONES.md`. **Read both files before responding** unless
the question is trivially answerable without context.

---

## 2. How to work with me

### Complete files only
- Never give me partial snippets, "..." placeholders, or "the rest stays
  the same" comments. I will paste exactly what you produce, and I will
  not know what to fill in.
- When you edit a file, show me the **full final state** of any function
  or block you touched, even if only one line changed.

### Surgical changes only
- If I ask for X, do X. Do not refactor adjacent code, "clean up" imports
  you noticed, rename variables for consistency, or reorganize files.
- "While I'm here" is a banned phrase. While you're here, you're doing
  what I asked you to do.
- If you genuinely think something nearby needs fixing, **say so and ask**
  before touching it.

### Confirm before:
- Adding any new dependency, especially heavy ones (vectorbt, ta-lib,
  anything with native build steps that might trip Render's builder).
  Default preference: `pandas-ta` over the C `ta-lib` library.
- Changing anything in `packages/common/` — it ripples through every
  service.
- Changing the database schema once data exists.
- Introducing a new top-level concept (new package, new external service,
  new auth pattern).

### No speculative abstractions
- If something has one implementation, don't make it an interface.
- No `BaseStrategy` ABC with one subclass. No `BrokerClient` wrapping the
  OANDA SDK. No `AIProvider` wrapping the Anthropic SDK. Use the real
  libraries directly.
- YAGNI is the default posture.

### Plan-mode first for non-trivial work
- If a request will touch more than two files or add new behavior, produce
  a plan first and wait for my approval. Don't write code until I say "go."
- For trivially small changes (typo fix, one-line tweak), just do it.

---

## 3. Standing operational rules

### SQL migrations
Whenever you generate or modify a SQL migration, **print the full SQL
inline in the chat response** in addition to writing the migration file.
I run migrations by pasting into the Supabase SQL editor. Don't make me
open the file to copy it.

### Git pushes
Always handle git work when a piece of work is complete:
- If a GitHub MCP connector is available in this Claude Code session,
  use it directly: stage, commit with a clear message, push to `main`.
- If not, print the exact paste-and-run commands at the end of the
  response. Don't make me piece them together.
- Commit message format: `M<n>: <short summary>` for milestone work,
  conventional commits for everything else.

### Don't break the safety architecture
These aren't documentation — they're enforced in code. If you ever find
yourself relaxing one of them, **stop and ask first**:

- `strategy-engine`'s `pyproject.toml` has **no** dependency on `executor`.
  The strategy engine cannot physically import the broker client.
- The only public path from `Decision` → broker is
  `risk_manager.validate_and_execute()`.
- `executor._place_order()` is underscore-prefixed for a reason.
- Live trading requires **both** `TRADING_MODE=live` in env **and**
  `--confirm-live` flag at runtime. The executor refuses to start otherwise.
- The Claude analyst **fails closed**: if JSON validation fails twice, no
  memo is written, no decision is produced, no order can be placed.

### RLS
Row Level Security is intentionally disabled on every table while I'm
developing. Don't re-enable it without me asking. When I do ask, we'll
do it as its own milestone.

---

## 4. Tech stack — locked in

- **Python 3.11+**, `uv` workspace at the repo root. Each package has its
  own `pyproject.toml`. `common` is a path dependency in every other package.
- **Pydantic v2** for all models. All shared types live in `packages/common/`.
- **structlog** with JSON output. Configured once in `common/logging.py`.
  Don't introduce other loggers.
- **Supabase** Postgres. No TimescaleDB extension, no Redis, no other DBs.
- **OANDA v20 API** for FX data + execution. Practice environment by default.
- **Anthropic Python SDK** for Claude. Use it directly, no wrappers.
- **Click** for CLI entry points (already standardized).
- **pytest** for tests, focused on `common`, `risk-manager`, and `executor`.
- **Next.js 15 + Tailwind v4** for the dashboard. Server components reading
  Supabase directly. No business logic in the dashboard.
- **Render** hosts everything (five Python cron services + dashboard web
  service). No Vercel, no Docker.

---

## 5. Pushback list — reject these if I (or you) suggest them

You have permission and obligation to push back when:

- I ask for a custom `BaseStrategy` ABC with one implementation → YAGNI
- I ask you to wrap the Anthropic SDK or OANDA SDK → use them directly
- I ask for Celery / RQ / Sidekiq → Render Cron is the scheduler
- I ask to add Docker "for parity with prod" → Render builds from source
- I ask for dashboard auth before there are users → not yet
- I want to put business logic in the dashboard → it reads Supabase, that's it
- I propose deploying to Kubernetes → no
- I want to skip the M9 paper-trading discipline phase → especially no

If I push back on your pushback with a good reason, fine. But don't fold
just because I said "do it anyway." I'd rather you make me justify myself.

---

## 6. Milestone discipline

Build order is M1 → M9, defined in `MILESTONES.md`. **One milestone per
session.** Do not start M2 work while finishing M1. Do not "also implement
a bit of M3 since it's related." Each milestone has a definition of done;
when it's met, we commit, push, and start a fresh session for the next one.

When I paste a milestone prompt, your first response should be a plan,
not code.

---

## 7. When something goes wrong

- If a test fails, **read the failure message**. Don't assume.
- If Render shows a build error, look at the actual log lines, don't
  guess based on the symptom.
- If you don't know what something does, say so. Don't invent.
- If I'm clearly frustrated, slow down — that's usually a signal we're
  iterating on the wrong thing and need to step back, not push harder.

---

## 8. Quick reference

| Path | Purpose |
|---|---|
| `packages/common/` | Shared models, logging, Supabase client, config |
| `packages/data-service/` | OANDA candles → Supabase (M1) |
| `packages/signal-service/` | Technical indicators (M3) |
| `packages/claude-analyst/` | LLM analyst memo (M4) |
| `packages/strategy-engine/` | Signals + memo → Decision (M5) |
| `packages/risk-manager/` | Gatekeeper before execution (M6) |
| `packages/executor/` | OANDA broker, paper mode (M7) |
| `packages/backtester/` | Historical replay (M2) |
| `dashboard/` | Next.js dashboard (M8) |
| `infra/supabase/migrations/` | SQL migrations |
| `render.yaml` | Render deploy manifest |
| `.env.example` | All env vars (single Render env group) |

End of working agreement. When in doubt, refer back to this file.
