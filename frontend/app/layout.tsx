import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ChartDetector-Kronos",
  description: "AI-assisted crypto chart analysis. Not financial advice.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="mx-auto max-w-5xl px-4 py-6">
          <header className="mb-10 flex flex-wrap items-end justify-between gap-4 border-b border-white/10 pb-4">
            <div>
              <p className="font-display text-3xl tracking-tight text-accent">ChartDetector</p>
              <p className="text-sm text-slate-400">Kronos-assisted chart analysis · not financial advice</p>
            </div>
            <nav className="flex gap-4 text-sm text-slate-300">
              <a href="/">Home</a>
              <a href="/dashboard">Dashboard</a>
              <a href="/live">Live</a>
              <a href="/upload">Upload</a>
              <a href="/pricing">Pricing</a>
              <a href="/account">Account</a>
              <a href="/login">Login</a>
            </nav>
          </header>
          {children}
          <footer className="mt-16 border-t border-white/10 pt-4 text-xs text-slate-500">
            Observations and uncertain scenarios only. No buy/sell signals. Kronos forecasts are experimental.
          </footer>
        </div>
      </body>
    </html>
  );
}
