export default function HomePage() {
  return (
    <main className="space-y-8">
      <section className="max-w-2xl">
        <h1 className="font-display text-4xl leading-tight text-white md:text-5xl">
          ChartDetector
        </h1>
        <p className="mt-4 text-lg text-slate-300">
          Upload a chart screenshot or pick a live crypto market. We combine what is visible on the
          chart with validated OHLCV data and an experimental Kronos-mini forecast.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <a
            href="/dashboard"
            className="rounded bg-accent px-4 py-2 font-medium text-ink hover:opacity-90"
          >
            Open dashboard
          </a>
          <a
            href="/pricing"
            className="rounded border border-white/20 px-4 py-2 text-slate-200 hover:bg-white/5"
          >
            Pricing
          </a>
        </div>
      </section>
      <p className="rounded border border-warn/40 bg-warn/10 px-3 py-2 text-sm text-warn">
        Kronos did not beat a last-close baseline in Phase 0 validation. Forecasts are labeled
        experimental and may be disabled per symbol/timeframe.
      </p>
    </main>
  );
}
