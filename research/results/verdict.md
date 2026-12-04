# Kronos Phase 0 Verdict

- Mode: `medium` (recovered from aborted 90-minute run)
- Lookback: `256`
- Horizons: `[12, 24]`
- Windows/cell: `16`
- Paths/window: `5`
- Device: `cpu`
- Completeness: mini=128/128, small=128/128, base=52/128 (base incomplete)

## Recommendation

- **Label:** `experimental_or_defer`
- **Model:** `Kronos-mini`
- **Lookback / horizon:** `256` / `12`
- **Reason:** No completed Kronos variant clearly beat last-close on MAE under this walk-forward protocol. Ship forecast as experimental or defer.

## Model comparison (mean over evaluated cells; vs last-close)

| Model | N | Kronos MAE | Last-close MAE | Lift % | P10-P90 cov | Beats last-close? | s/path | Peak RSS MB |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| mini | 128 | 751.6208 | 631.5111 | -19.0 | 0.308 | no | 0.63 | 306 |
| small | 128 | 926.2633 | 631.5111 | -46.7 | 0.190 | no | 2.64 | 417 |
| base | 52 | 1459.3263 | 1038.5369 | -40.5 | 0.240 | no | 6.02 | 550 |

## Resource profile (CX33-like CPU)

- **mini**: load 4.8s / 279 MB; infer batch 3.2s (0.63s/path), peak 306 MB
- **small**: load 1.5s / 388 MB; infer batch 13.2s (2.64s/path), peak 417 MB
- **base**: load 2.6s / 846 MB; infer batch 30.1s (6.02s/path), peak 550 MB

## Notes

- Run aborted after ~90 minutes while evaluating Kronos-base; mini and small finished all 128 windows.
- Console recovery compares against last-close only (printed metric).
- P10–P90 coverage is far below the ~80% target → bands are overconfident under this sampling.
- Plain conclusion: **Kronos did not beat the last-close baseline** on this protocol. Treat as experimental or defer.
