"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function LiveAnalysisPage() {
  const [symbol, setSymbol] = useState("BTCUSDT");
  const [timeframe, setTimeframe] = useState("1h");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<Record<string, unknown> | null>(null);

  async function run() {
    setLoading(true);
    setError(null);
    setReport(null);
    try {
      const res = await fetch(`${API}/api/v1/analyze/market`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbol, timeframe, asset_class: "crypto", sync: true }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail ? JSON.stringify(data.detail) : res.statusText);
      setReport(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "request failed");
    } finally {
      setLoading(false);
    }
  }

  const body = report?.report as Record<string, unknown> | undefined;
  const direction = body?.direction as Record<string, unknown> | undefined;
  const forecast = body?.model_forecast as Record<string, unknown> | undefined;
  const provenance = body?.data_provenance as Record<string, unknown> | undefined;

  return (
    <main className="space-y-6">
      <h1 className="font-display text-3xl">Live market analysis</h1>
      <p className="text-slate-300">
        Fetches Binance candles, computes indicators, runs experimental Kronos-mini. Not financial advice.
      </p>
      <div className="flex flex-wrap gap-3 rounded-lg border border-white/10 bg-panel p-4">
        <label className="text-sm">
          Symbol
          <input
            className="mt-1 block rounded border border-white/20 bg-ink px-3 py-2"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
          />
        </label>
        <label className="text-sm">
          Timeframe
          <select
            className="mt-1 block rounded border border-white/20 bg-ink px-3 py-2"
            value={timeframe}
            onChange={(e) => setTimeframe(e.target.value)}
          >
            {["15m", "1h", "4h", "1d"].map((tf) => (
              <option key={tf} value={tf}>
                {tf}
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={run}
          disabled={loading}
          className="self-end rounded bg-accent px-4 py-2 font-medium text-ink disabled:opacity-50"
        >
          {loading ? "Running Kronos…" : "Analyze"}
        </button>
      </div>
      {error && <p className="text-sm text-red-300">{error}</p>}
      {body && (
        <section className="space-y-3 rounded-lg border border-white/10 bg-panel p-4 text-sm">
          <p className="text-warn">
            Outlook: <strong>{String(direction?.outlook)}</strong> ({String(direction?.confidence)}) ·{" "}
            {String(forecast?.quality_label)}
          </p>
          <p>
            Provider: {String(provenance?.provider)} · candles: {String(provenance?.candle_count)} ·
            fetched: {String(provenance?.fetched_at)}
          </p>
          <p>
            Horizon: {String(forecast?.horizon)} · lookback: {String(forecast?.lookback)} · model:{" "}
            {String(forecast?.model)}
          </p>
          <details>
            <summary className="cursor-pointer text-accent">Full JSON</summary>
            <pre className="mt-2 max-h-96 overflow-auto whitespace-pre-wrap break-all text-xs text-slate-300">
              {JSON.stringify(report, null, 2)}
            </pre>
          </details>
          <p className="text-xs text-slate-500">{String(body.disclaimer)}</p>
        </section>
      )}
    </main>
  );
}
