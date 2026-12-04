# ChartDetector-Kronos

Web-only SaaS for AI-assisted technical analysis of crypto charts.

**Not financial advice.** Outputs are observations, uncertain scenarios, and invalidation conditions only.

## Status

- **Phase 0 (done — awaiting approval):** Kronos did **not** beat last-close on this protocol. Treat forecasts as **experimental** or defer. Details: `docs/kronos_validation.md`, `research/results/verdict.md`.
- Later phases: foundation, screenshot analysis, live + Kronos pipeline, report UX, SaaS/compliance.

## Layout (growing)

```
backend/          FastAPI + market data providers
frontend/         Next.js (Phase 1+)
infrastructure/   Docker Compose / Caddy (Phase 1+)
research/         Kronos validation
docs/             Architecture & runbooks
```

## Phase 0 quick start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r research/requirements.txt
python research/run_kronos_validation.py --quick
```

## License notes

Kronos (`research/vendor/kronos`) is MIT-licensed (Copyright (c) 2025 ShiYu). Retain the notice when distributing.
