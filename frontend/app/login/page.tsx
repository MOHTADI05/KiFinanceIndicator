export default function LoginPage() {
  return (
    <main className="mx-auto max-w-md space-y-4">
      <h1 className="font-display text-3xl">Login / Register</h1>
      <p className="text-slate-300">
        Supabase Auth (EU) wires in next. Local API currently uses <code>DEV_AUTH_BYPASS</code>.
      </p>
      <form className="space-y-3 rounded-lg border border-white/10 bg-panel p-4">
        <label className="block text-sm">
          Email
          <input className="mt-1 w-full rounded border border-white/20 bg-ink px-3 py-2" type="email" />
        </label>
        <label className="block text-sm">
          Password
          <input className="mt-1 w-full rounded border border-white/20 bg-ink px-3 py-2" type="password" />
        </label>
        <button type="button" className="w-full rounded bg-accent py-2 font-medium text-ink">
          Continue (stub)
        </button>
      </form>
    </main>
  );
}
