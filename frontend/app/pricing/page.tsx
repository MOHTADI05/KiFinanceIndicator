const plans = [
  { name: "Free", price: "€0", blurb: "Limited analyses / month" },
  { name: "Pro", price: "€19", blurb: "Higher quotas + history" },
];

export default function PricingPage() {
  return (
    <main className="space-y-6">
      <h1 className="font-display text-3xl">Pricing</h1>
      <p className="text-slate-300">Static for now. Stripe Checkout lands after core flows work.</p>
      <div className="grid gap-4 sm:grid-cols-2">
        {plans.map((p) => (
          <article key={p.name} className="rounded-lg border border-white/10 bg-panel p-5">
            <h2 className="text-xl text-accent">{p.name}</h2>
            <p className="mt-2 text-3xl text-white">{p.price}</p>
            <p className="mt-2 text-sm text-slate-400">{p.blurb}</p>
          </article>
        ))}
      </div>
    </main>
  );
}
