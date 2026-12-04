# ChartDetector-Kronos

Web SaaS for AI-assisted crypto chart analysis (screenshot + live OHLCV). **Not financial advice.**

## Status

- **Phase 0 done:** Kronos did not beat last-close → forecasts **experimental** (`Kronos-mini`, lookback 256). See `docs/kronos_validation.md`.
- **Phase 1 done:** FastAPI foundation, schema, market routes, Docker Compose, Next shell, CI.
- **Phase 2 done:** live market analysis + experimental Kronos-mini. UI: `/live`.
- **Phase 3 (screenshot vision) done:** `POST /api/v1/analyze/image` + confirm → same Kronos pipeline. UI: `/upload`. Needs `OPENAI_API_KEY`.

## Quick start (local API)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
copy .env.example .env
set PYTHONPATH=backend
uvicorn app.main:app --reload --app-dir backend
```

Health: `GET /api/v1/health` · Docs: `/api/docs`

Docker: `docker compose -f infrastructure/docker-compose.yml up --build`

## Layout

```
backend/           FastAPI + Alembic + market data
frontend/          Next.js App Router shell
infrastructure/    Compose + Caddy
research/          Kronos validation
docs/              Architecture + validation
```

## Disclaimer

No buy/sell signals. Kronos bands are not calibrated probabilities. Verify provider ToS before commercial launch.
