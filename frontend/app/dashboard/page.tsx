export default function DashboardPage() {
  return (
    <main className="space-y-6">
      <h1 className="font-display text-3xl">Dashboard</h1>
      <p className="text-slate-300">Shell only — analysis upload and live market pages come next.</p>
      <ul className="grid gap-3 sm:grid-cols-3">
        {["Total analyses", "Recent", "Usage"].map((label) => (
          <li key={label} className="rounded-lg border border-white/10 bg-panel p-4">
            <p className="text-xs uppercase tracking-wide text-slate-500">{label}</p>
            <p className="mt-2 text-2xl text-white">—</p>
          </li>
        ))}
      </ul>
    </main>
  );
}
