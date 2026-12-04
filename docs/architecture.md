# Architecture (Phase 1)

Monorepo: `frontend/` (Next.js), `backend/` (FastAPI), `infrastructure/` (Compose+Caddy), `research/` (Kronos eval), `docs/`.

**Data path:** provider → validate candles → indicators → Kronos-mini (experimental) → directional service → report JSON.

**Auth:** Supabase JWT verified in API; local `users` row by Supabase UUID.

**Jobs:** Redis + RQ worker (separate container). Not BackgroundTasks.

**Phase 0:** Kronos did not beat last-close; forecasts labeled `experimental`. Default model `NeoQuasar/Kronos-mini`, lookback 256.
