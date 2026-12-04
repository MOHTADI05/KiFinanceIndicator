# Research — Phase 0 Kronos validation

## Goal

Decide whether pretrained Kronos (mini / small / base) beats simple baselines on crypto OHLCV **before** building product UI around forecasts.

## Protocol

- Data via `backend.app.services.market_data` (Binance public klines).
- Symbols: BTCUSDT, ETHUSDT; timeframes: 1h, 4h.
- Chronological walk-forward only (no future leakage).
- Baselines: last-close, drift, moving-average rule.
- Metrics: MAE/RMSE of close, directional accuracy, 10th–90th band coverage (~80% target).
- Resources: wall time + peak RSS on CPU (CX33-like 4 vCPU / 8 GB profile).

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r research/requirements.txt
```

Kronos source is vendored at `research/vendor/kronos` (MIT). Weights download from Hugging Face on first run.

## Run

```bash
# Smoke test (few windows) — use this first
python research/run_kronos_validation.py --quick

# Full protocol
python research/run_kronos_validation.py
```

Outputs land in `research/results/`:

- `kronos_validation_latest.json`
- `verdict.md`

The notebook `kronos_validation.ipynb` mirrors the same helpers for interactive inspection.

## Commercial data note

TODO before public launch: verify Binance (and any future provider) terms for commercial display / redistribution of market data. See also `backend/app/services/market_data/`.
