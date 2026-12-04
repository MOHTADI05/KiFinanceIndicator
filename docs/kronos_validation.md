# Kronos validation results (Phase 0)

## Protocol

| Setting | Value |
|---------|--------|
| Provider | Binance public klines via `MarketDataProvider` |
| Symbols | BTCUSDT, ETHUSDT |
| Timeframes | 1h, 4h |
| Lookback | 256 candles |
| Horizons | 12 and 24 candles |
| Windows | 16 chronological walk-forward windows / cell |
| Paths | 5 independent `sample_count=1` draws |
| Sampling | T=0.6, top_p=0.9 |
| Device | CPU |

## Completeness

| Model | Windows | Status |
|-------|--------:|--------|
| mini | 128/128 | complete |
| small | 128/128 | complete |
| base | 52/128 | incomplete (run timed out ~90 min) |

## Verdict

**Label: `experimental_or_defer`**

Kronos did **not** beat the last-close baseline on MAE for completed models:

| Model | Kronos MAE | Last-close MAE | Lift % | P10–P90 coverage |
|-------|----------:|---------------:|-------:|-----------------:|
| mini | 751.62 | 631.51 | −19.0% | 0.308 |
| small | 926.26 | 631.51 | −46.7% | 0.190 |
| base (partial) | 1459.33 | 1038.54 | −40.5% | 0.240 |

If a forecast UI ships in MVP anyway, use **Kronos-mini** (fastest, least-bad MAE, ~0.63s/path, ~306 MB peak) with lookback **256** / horizon **12**, labeled **experimental**. Prefer deferring until a better protocol or model wins.

Calibration fails the ~80% target for a nominal 10th–90th band (observed ~19–31%).

## Resources (this machine / CX33-like CPU)

- mini: ~0.63 s/path, peak ~306 MB
- small: ~2.64 s/path, peak ~417 MB
- base: ~6.02 s/path, peak ~550 MB

## Reproduce

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r research/requirements.txt
python research/run_kronos_validation.py --n-windows 16 --n-paths 5
```

Artifacts: `research/results/verdict.md`, `research/results/kronos_validation_latest.json`.

## Caveats

- The medium run aborted during Kronos-base; verdict recovered from the console log.
- Per-window log lines only printed last-close MAE (drift/MA were scored live but not echoed).
- Do not tune hyperparameters until the protocol itself is trusted.
- TODO before launch: verify market-data provider commercial terms.
