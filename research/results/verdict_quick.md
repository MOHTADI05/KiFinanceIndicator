# Kronos Phase 0 Verdict

- Mode: `quick`
- Lookback: `256`
- Horizons: `[12]`
- Windows/cell: `4`
- Paths/window: `3`
- Device: `cpu`

## Recommendation

- **Label:** `experimental_or_defer`
- **Model:** `Kronos-small`
- **Lookback / horizon:** `256` / `12`
- **Reason:** No Kronos variant clearly beat last-close / drift / MA baselines on MAE under this walk-forward protocol. Ship as experimental or defer.

## Model comparison (mean over evaluated cells)

| Model | Kronos MAE | Best baseline MAE | Lift % | DirAcc | P10-P90 cov | Beats? | s/path | Peak RSS MB |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| small | 640.3984 | 547.8377 | -16.9 | 0.604 | 0.188 | no | 2.68 | 401 |
| base | 891.5009 | 547.8377 | -62.7 | 0.542 | 0.188 | no | 5.32 | 717 |

## Resource profile (CX33-like CPU)

- **small**: load 6.0s / 366 MB; infer batch 8.0s (2.68s/path), peak 401 MB
- **base**: load 2.6s / 919 MB; infer batch 16.0s (5.32s/path), peak 717 MB

## Notes

- Evaluation is chronological walk-forward with no future leakage.
- Kronos percentile bands are from independent sample_count=1 paths.
- Target coverage for a nominal 10th-90th band is ~80%.
- Do not tune hyperparameters until the protocol itself is trusted.
