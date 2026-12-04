"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [visionResp, setVisionResp] = useState<Record<string, unknown> | null>(null);
  const [symbol, setSymbol] = useState("");
  const [timeframe, setTimeframe] = useState("1h");
  const [finalReport, setFinalReport] = useState<Record<string, unknown> | null>(null);

  async function upload() {
    if (!file) return;
    setLoading(true);
    setError(null);
    setFinalReport(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${API}/api/v1/analyze/image`, { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail));
      setVisionResp(data);
      const v = data.vision as { symbol?: string; timeframe?: string };
      setSymbol((v.symbol || "BTCUSDT").toUpperCase());
      setTimeframe(v.timeframe || "1h");
    } catch (e) {
      setError(e instanceof Error ? e.message : "upload failed");
    } finally {
      setLoading(false);
    }
  }

  async function confirm() {
    if (!visionResp?.id) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API}/api/v1/analyze/image/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          analysis_id: visionResp.id,
          symbol,
          timeframe,
          asset_class: "crypto",
          sync: true,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail));
      setFinalReport(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "confirm failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="space-y-6">
      <h1 className="font-display text-3xl">Screenshot analysis</h1>
      <p className="text-slate-300">
        Upload a chart image. Confirm symbol/timeframe, then we fetch real candles and run experimental Kronos.
        Images go to OpenAI as processor. Not financial advice.
      </p>
      <div className="space-y-3 rounded-lg border border-white/10 bg-panel p-4">
        <input
          type="file"
          accept="image/png,image/jpeg,image/webp"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
        />
        <button
          type="button"
          disabled={!file || loading}
          onClick={upload}
          className="rounded bg-accent px-4 py-2 font-medium text-ink disabled:opacity-50"
        >
          {loading ? "Working…" : "Upload & detect"}
        </button>
      </div>
      {error && <p className="text-sm text-red-300">{error}</p>}
      {visionResp && (
        <section className="space-y-3 rounded-lg border border-white/10 bg-panel p-4 text-sm">
          <p>Status: {String(visionResp.status)} · confirm needed: {String(visionResp.requires_confirmation)}</p>
          <div className="flex flex-wrap gap-3">
            <label>
              Symbol
              <input
                className="mt-1 block rounded border border-white/20 bg-ink px-3 py-2"
                value={symbol}
                onChange={(e) => setSymbol(e.target.value.toUpperCase())}
              />
            </label>
            <label>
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
              disabled={loading}
              onClick={confirm}
              className="self-end rounded bg-accent px-4 py-2 font-medium text-ink disabled:opacity-50"
            >
              Confirm & run Kronos
            </button>
          </div>
          <details>
            <summary className="cursor-pointer text-accent">Vision JSON</summary>
            <pre className="mt-2 max-h-64 overflow-auto text-xs text-slate-300">
              {JSON.stringify(visionResp, null, 2)}
            </pre>
          </details>
        </section>
      )}
      {finalReport && (
        <section className="rounded-lg border border-warn/40 bg-warn/10 p-4 text-sm">
          <p>
            Final outlook:{" "}
            {String(((finalReport.report as Record<string, unknown>)?.direction as Record<string, unknown>)?.outlook)}
          </p>
          <details>
            <summary className="cursor-pointer text-accent">Report JSON</summary>
            <pre className="mt-2 max-h-96 overflow-auto text-xs">{JSON.stringify(finalReport, null, 2)}</pre>
          </details>
        </section>
      )}
    </main>
  );
}
