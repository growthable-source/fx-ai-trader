-- =============================================================================
-- fx-ai-trader — initial schema
-- =============================================================================
-- Plain Postgres, no extensions required. Apply via Supabase CLI
-- (`supabase db push`) or paste into the Supabase SQL editor.
--
-- RLS is intentionally disabled on every table while you're developing.
-- Lock it down before exposing the dashboard to anyone but yourself.
-- =============================================================================


-- --- candles ---------------------------------------------------------------
-- OHLCV bars from OANDA. Composite primary key prevents duplicate rows
-- when the data-service re-fetches the same window.
create table if not exists candles (
    instrument   text        not null,
    granularity  text        not null,
    ts           timestamptz not null,
    o            numeric(18, 8) not null,
    h            numeric(18, 8) not null,
    l            numeric(18, 8) not null,
    c            numeric(18, 8) not null,
    volume       bigint      not null default 0,
    primary key (instrument, granularity, ts)
);

-- Time-descending lookup is the most common access pattern.
create index if not exists idx_candles_instrument_ts
    on candles (instrument, ts desc);


-- --- signals ---------------------------------------------------------------
create table if not exists signals (
    id          uuid        primary key default gen_random_uuid(),
    instrument  text        not null,
    ts          timestamptz not null,
    name        text        not null,
    value       double precision not null,
    metadata    jsonb       not null default '{}'::jsonb,
    created_at  timestamptz not null default now()
);

create index if not exists idx_signals_instrument_name_ts
    on signals (instrument, name, ts desc);


-- --- memos -----------------------------------------------------------------
-- Output from the Claude analyst. Stores raw response for replay/audit.
create table if not exists memos (
    id            uuid        primary key default gen_random_uuid(),
    ts            timestamptz not null default now(),
    instruments   text[]      not null,
    thesis        text        not null,
    conviction    double precision not null check (conviction between 0 and 1),
    bias          text        not null check (bias in ('long', 'short', 'flat')),
    risk_factors  text[]      not null default '{}',
    raw_response  jsonb,
    model         text,
    valid         boolean     not null default true
);

create index if not exists idx_memos_ts on memos (ts desc);


-- --- decisions -------------------------------------------------------------
create table if not exists decisions (
    id               uuid        primary key default gen_random_uuid(),
    ts               timestamptz not null default now(),
    instrument       text        not null,
    side             text        not null check (side in ('long', 'short', 'flat')),
    size_units       integer     not null,
    reason           text        not null,
    memo_id          uuid        references memos(id) on delete set null,
    signal_snapshot  jsonb       not null default '{}'::jsonb,
    status           text        not null default 'pending'
                       check (status in ('pending','executed','rejected','expired'))
);

create index if not exists idx_decisions_status_ts
    on decisions (status, ts desc);
create index if not exists idx_decisions_instrument_ts
    on decisions (instrument, ts desc);


-- --- risk_checks -----------------------------------------------------------
-- One row per evaluated decision, regardless of pass/fail. The audit trail.
create table if not exists risk_checks (
    id                uuid        primary key default gen_random_uuid(),
    decision_id       uuid        not null references decisions(id) on delete cascade,
    ts                timestamptz not null default now(),
    checks            jsonb       not null default '{}'::jsonb,
    passed            boolean     not null,
    rejection_reason  text,
    final_size_units  integer
);

create index if not exists idx_risk_checks_decision
    on risk_checks (decision_id);


-- --- orders ----------------------------------------------------------------
create table if not exists orders (
    id              uuid        primary key default gen_random_uuid(),
    decision_id     uuid        not null references decisions(id) on delete cascade,
    ts              timestamptz not null default now(),
    broker_order_id text,
    instrument      text        not null,
    side            text        not null check (side in ('long','short','flat')),
    units           integer     not null,
    type            text        not null default 'market'
                      check (type in ('market','limit','stop')),
    status          text        not null default 'pending'
                      check (status in ('pending','filled','partially_filled','cancelled','rejected'))
);

create index if not exists idx_orders_decision on orders (decision_id);


-- --- fills -----------------------------------------------------------------
create table if not exists fills (
    id          uuid        primary key default gen_random_uuid(),
    order_id    uuid        not null references orders(id) on delete cascade,
    ts          timestamptz not null,
    units       integer     not null,
    price       numeric(18, 8) not null,
    commission  numeric(18, 8) not null default 0
);

create index if not exists idx_fills_order on fills (order_id);


-- --- positions -------------------------------------------------------------
create table if not exists positions (
    id                uuid        primary key default gen_random_uuid(),
    instrument        text        not null,
    opened_ts         timestamptz not null,
    closed_ts         timestamptz,
    units             integer     not null,
    avg_entry_price   numeric(18, 8) not null,
    avg_exit_price    numeric(18, 8),
    realized_pnl      numeric(18, 8) not null default 0,
    unrealized_pnl    numeric(18, 8) not null default 0
);

create index if not exists idx_positions_open
    on positions (instrument)
    where closed_ts is null;


-- --- daily_pnl -------------------------------------------------------------
create table if not exists daily_pnl (
    date              date primary key,
    realized_pnl      numeric(18, 8) not null default 0,
    unrealized_pnl    numeric(18, 8) not null default 0,
    account_balance   numeric(18, 8) not null default 0,
    drawdown_pct      double precision not null default 0
);


-- --- backtest_runs ---------------------------------------------------------
create table if not exists backtest_runs (
    id            uuid        primary key default gen_random_uuid(),
    started_ts    timestamptz not null default now(),
    finished_ts   timestamptz,
    config        jsonb       not null default '{}'::jsonb,
    report        jsonb       not null default '{}'::jsonb
);

create index if not exists idx_backtest_runs_started
    on backtest_runs (started_ts desc);


-- =============================================================================
-- RLS — disabled for every table during development.
-- Re-enable + add policies before exposing the dashboard publicly.
-- =============================================================================

alter table candles        disable row level security;
alter table signals        disable row level security;
alter table memos          disable row level security;
alter table decisions      disable row level security;
alter table risk_checks    disable row level security;
alter table orders         disable row level security;
alter table fills          disable row level security;
alter table positions      disable row level security;
alter table daily_pnl      disable row level security;
alter table backtest_runs  disable row level security;
