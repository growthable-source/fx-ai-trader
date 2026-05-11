/**
 * Placeholder landing page. Replaces in M8 with the real dashboard.
 *
 * Visual direction: terminal/instrument panel. Dark canvas, mono type,
 * a single warm-amber accent, a "system armed" status indicator that
 * reads as "the infra is alive but the strategy hasn't been built yet."
 */
export default function Home() {
  const buildTimestamp = new Date().toISOString().replace("T", " ").slice(0, 19);

  return (
    <main className="relative z-10 min-h-svh flex items-center justify-center px-6 py-12">
      <div className="w-full max-w-2xl">
        {/* Top bar: ticker + status */}
        <header className="flex items-center justify-between mb-16 text-[11px] uppercase tracking-[0.2em] text-[var(--color-ink-faint)]">
          <span>fx-ai-trader / dashboard</span>
          <span className="flex items-center gap-2">
            <span className="armed-dot inline-block w-1.5 h-1.5 rounded-full" />
            <span className="text-[var(--color-armed)]">infra online</span>
          </span>
        </header>

        {/* Body */}
        <div className="stagger-in space-y-10">
          <div className="text-[var(--color-ink-dim)] text-sm leading-relaxed">
            <span className="text-[var(--color-accent)]">$</span>{" "}
            <span className="text-[var(--color-ink)]">cat</span>{" "}
            <span className="text-[var(--color-ink-dim)]">/etc/status</span>
          </div>

          <h1
            className="text-6xl md:text-7xl text-[var(--color-ink)] leading-[0.95] tracking-tight"
            style={{ fontFamily: "var(--font-display)", fontStyle: "italic" }}
          >
            The skeleton is up.
            <br />
            <span className="text-[var(--color-accent)]">
              The strategy is not.
            </span>
          </h1>

          <p className="text-[var(--color-ink-dim)] text-base leading-relaxed max-w-xl">
            This is the placeholder for the fx-ai-trader dashboard. The Render
            cron jobs and Supabase schema are wired up — but the dashboard UI
            ships in milestone <span className="text-[var(--color-ink)]">M8</span>,
            after the data pipeline, signals, analyst, strategy engine, risk
            manager, and executor are live and proven.
          </p>

          {/* Milestone progress — visual signpost only */}
          <div className="border-y border-[var(--color-rule)] py-6">
            <div className="grid grid-cols-9 gap-2 text-[10px] font-medium tracking-widest uppercase text-[var(--color-ink-faint)]">
              {[
                { id: "M0", label: "scaffold", done: true },
                { id: "M1", label: "data", done: false },
                { id: "M2", label: "backtest", done: false },
                { id: "M3", label: "signals", done: false },
                { id: "M4", label: "analyst", done: false },
                { id: "M5", label: "strategy", done: false },
                { id: "M6", label: "risk", done: false },
                { id: "M7", label: "exec", done: false },
                { id: "M8", label: "ui", done: false },
              ].map((m) => (
                <div
                  key={m.id}
                  className="flex flex-col items-center gap-1.5"
                  title={`${m.id}: ${m.label}`}
                >
                  <div
                    className={
                      "h-1 w-full rounded-full transition-colors " +
                      (m.done
                        ? "bg-[var(--color-armed)]"
                        : "bg-[var(--color-rule)]")
                    }
                  />
                  <span
                    className={
                      m.done
                        ? "text-[var(--color-armed)]"
                        : "text-[var(--color-ink-faint)]"
                    }
                  >
                    {m.id}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Footer line */}
          <footer className="flex items-center justify-between text-[11px] text-[var(--color-ink-faint)] uppercase tracking-[0.2em]">
            <span>build · {buildTimestamp} utc</span>
            <span className="text-[var(--color-accent-dim)]">
              research software · not financial advice
            </span>
          </footer>
        </div>
      </div>
    </main>
  );
}
