"""Chronological walk-forward evaluation (no future leakage)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# Allow importing backend package from repo root.
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.services.market_data.binance import BinanceMarketDataProvider
from backend.app.services.market_data.validator import validate_candles

from .baselines import drift_forecast, last_close_forecast, moving_average_rule_forecast
from .kronos_runner import load_kronos, path_percentiles, sample_close_paths
from .metrics import (
    band_coverage,
    mae,
    pointwise_directional_accuracy,
    rmse,
    summarize_window_scores,
)
from .resources import measure_resources


@dataclass
class EvalConfig:
    symbols: list[str]
    timeframes: list[str]
    models: list[str]
    lookback: int = 256
    horizons: list[int] | None = None
    n_windows: int = 24
    n_paths: int = 10
    history_days_1h: int = 180
    history_days_4h: int = 400
    device: str = "cpu"
    temperature: float = 0.6
    top_p: float = 0.9
    results_dir: str = "research/results"

    def __post_init__(self) -> None:
        if self.horizons is None:
            self.horizons = [12, 24]


def stride_for_timeframe(timeframe: str) -> int:
    if timeframe == "1h":
        return 48
    if timeframe == "4h":
        return 12
    return 24


def fetch_history(
    provider: BinanceMarketDataProvider,
    symbol: str,
    timeframe: str,
    cfg: EvalConfig,
) -> pd.DataFrame:
    end = datetime.now(timezone.utc)
    days = cfg.history_days_1h if timeframe == "1h" else cfg.history_days_4h
    start = end - timedelta(days=days)
    df = provider.get_candles(symbol, timeframe, start, end)
    result = validate_candles(df, timeframe=timeframe, reject_on_gaps=False)
    if not result.ok:
        raise RuntimeError(
            f"candle validation failed for {symbol} {timeframe}: {result.errors}"
        )
    return df


def evaluate_window(
    history: pd.DataFrame,
    future: pd.DataFrame,
    *,
    bundle: Any | None,
    horizon: int,
    n_paths: int,
    temperature: float,
    top_p: float,
) -> dict[str, Any]:
    y_true = future["close"].to_numpy(dtype=np.float64)
    y_ref = float(history["close"].iloc[-1])
    scores: dict[str, Any] = {"y_ref": y_ref}

    # Baselines
    pred_last = last_close_forecast(history, horizon)
    pred_drift = drift_forecast(history, horizon)
    pred_ma, ma_dir = moving_average_rule_forecast(history, horizon)

    for name, pred in (
        ("last_close", pred_last),
        ("drift", pred_drift),
        ("ma_rule", pred_ma),
    ):
        scores[f"{name}_mae"] = mae(y_true, pred)
        scores[f"{name}_rmse"] = rmse(y_true, pred)
        scores[f"{name}_dir_acc"] = pointwise_directional_accuracy(y_true, pred, y_ref)

    scores["ma_rule_direction"] = ma_dir

    if bundle is not None:
        paths = sample_close_paths(
            bundle,
            history,
            future["timestamp"],
            n_paths=n_paths,
            temperature=temperature,
            top_p=top_p,
        )
        bands = path_percentiles(paths)
        pred = bands["p50"]
        scores["kronos_mae"] = mae(y_true, pred)
        scores["kronos_rmse"] = rmse(y_true, pred)
        scores["kronos_dir_acc"] = pointwise_directional_accuracy(y_true, pred, y_ref)
        scores["kronos_p10_p90_coverage"] = band_coverage(
            y_true, bands["p10"], bands["p90"]
        )
        # End-of-horizon point for track-record style summary
        scores["kronos_end_mae"] = float(abs(y_true[-1] - pred[-1]))
        scores["last_close_end_mae"] = float(abs(y_true[-1] - pred_last[-1]))
        scores["drift_end_mae"] = float(abs(y_true[-1] - pred_drift[-1]))

    return scores


def run_model_benchmark(
    cfg: EvalConfig,
    *,
    quick: bool = False,
) -> dict[str, Any]:
    provider = BinanceMarketDataProvider()
    results_dir = REPO_ROOT / cfg.results_dir
    results_dir.mkdir(parents=True, exist_ok=True)

    models = cfg.models
    n_windows = 4 if quick else cfg.n_windows
    horizons = [cfg.horizons[0]] if quick and cfg.horizons else (cfg.horizons or [12])
    n_paths = 3 if quick else cfg.n_paths

    candle_cache: dict[tuple[str, str], pd.DataFrame] = {}
    for symbol in cfg.symbols:
        for tf in cfg.timeframes:
            candle_cache[(symbol, tf)] = fetch_history(provider, symbol, tf, cfg)

    resource_profile: dict[str, Any] = {}
    all_summaries: list[dict[str, Any]] = []
    all_windows: list[dict[str, Any]] = []

    # Warm resource measurement: one inference per model on BTC 1h
    warm_df = candle_cache[(cfg.symbols[0], cfg.timeframes[0])]
    for model_key in models:
        print(f"\n=== Loading Kronos-{model_key} ===")
        with measure_resources() as load_res:
            bundle = load_kronos(model_key, device=cfg.device)
        hist = warm_df.iloc[: cfg.lookback]
        fut = warm_df.iloc[cfg.lookback : cfg.lookback + horizons[0]]
        with measure_resources() as infer_res:
            _ = sample_close_paths(
                bundle,
                hist,
                fut["timestamp"],
                n_paths=n_paths,
                temperature=cfg.temperature,
                top_p=cfg.top_p,
            )
        resource_profile[model_key] = {
            "load_seconds": load_res.elapsed_seconds,
            "load_peak_rss_mb": load_res.peak_rss_mb,
            "infer_batch_seconds": infer_res.elapsed_seconds,
            "infer_peak_rss_mb": infer_res.peak_rss_mb,
            "infer_seconds_per_path": infer_res.elapsed_seconds / max(n_paths, 1),
            "n_paths_measured": n_paths,
            "lookback": cfg.lookback,
            "horizon": horizons[0],
            "device": cfg.device,
        }
        print(json.dumps(resource_profile[model_key], indent=2))

        for symbol in cfg.symbols:
            for tf in cfg.timeframes:
                df = candle_cache[(symbol, tf)]
                stride = stride_for_timeframe(tf)
                for horizon in horizons:
                    min_needed = cfg.lookback + horizon + stride * (n_windows - 1)
                    if len(df) < min_needed:
                        raise RuntimeError(
                            f"insufficient candles for {symbol} {tf}: "
                            f"have {len(df)}, need {min_needed}"
                        )
                    # Anchor windows near the end (most recent regime), chronological order.
                    start_idx = len(df) - (cfg.lookback + horizon + stride * (n_windows - 1))
                    window_rows: list[dict[str, Any]] = []
                    for w in range(n_windows):
                        i0 = start_idx + w * stride
                        i1 = i0 + cfg.lookback
                        i2 = i1 + horizon
                        history = df.iloc[i0:i1]
                        future = df.iloc[i1:i2]
                        # Leakage guard: history ends before future starts.
                        assert history["timestamp"].iloc[-1] < future["timestamp"].iloc[0]
                        row = evaluate_window(
                            history,
                            future,
                            bundle=bundle,
                            horizon=horizon,
                            n_paths=n_paths,
                            temperature=cfg.temperature,
                            top_p=cfg.top_p,
                        )
                        row.update(
                            {
                                "model": model_key,
                                "symbol": symbol,
                                "timeframe": tf,
                                "horizon": horizon,
                                "window": w,
                                "history_end": history["timestamp"].iloc[-1].isoformat(),
                                "forecast_end": future["timestamp"].iloc[-1].isoformat(),
                            }
                        )
                        window_rows.append(row)
                        all_windows.append(row)
                        print(
                            f"{model_key} {symbol} {tf} h={horizon} w={w}: "
                            f"kronos_mae={row['kronos_mae']:.4f} "
                            f"last_mae={row['last_close_mae']:.4f} "
                            f"cov={row['kronos_p10_p90_coverage']:.3f}"
                        )

                    summary = summarize_window_scores(window_rows)
                    summary.update(
                        {
                            "model": model_key,
                            "symbol": symbol,
                            "timeframe": tf,
                            "horizon": horizon,
                            "lookback": cfg.lookback,
                            "n_paths": n_paths,
                        }
                    )
                    all_summaries.append(summary)

        # Free model before loading next (important on 8GB).
        del bundle

    verdict = build_verdict(all_summaries, resource_profile, cfg)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "config": asdict(cfg),
        "quick": quick,
        "resource_profile": resource_profile,
        "summaries": all_summaries,
        "windows": all_windows,
        "verdict": verdict,
    }

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = results_dir / f"kronos_validation_{'quick_' if quick else ''}{stamp}.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    latest = results_dir / ("kronos_validation_quick_latest.json" if quick else "kronos_validation_latest.json")
    latest.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md_path = results_dir / ("verdict_quick.md" if quick else "verdict.md")
    md_path.write_text(render_verdict_markdown(verdict, resource_profile, cfg, quick), encoding="utf-8")
    print(f"\nWrote {out_path}")
    print(f"Wrote {md_path}")
    return payload


def build_verdict(
    summaries: list[dict[str, Any]],
    resource_profile: dict[str, Any],
    cfg: EvalConfig,
) -> dict[str, Any]:
    if not summaries:
        return {"beats_baselines": False, "recommendation": "unavailable", "reason": "no results"}

    # Aggregate per model across all symbol/tf/horizon cells.
    by_model: dict[str, list[dict[str, Any]]] = {}
    for row in summaries:
        by_model.setdefault(row["model"], []).append(row)

    model_table: list[dict[str, Any]] = []
    for model, rows in by_model.items():
        kronos_mae = float(np.mean([r["kronos_mae"] for r in rows]))
        last_mae = float(np.mean([r["last_close_mae"] for r in rows]))
        drift_mae = float(np.mean([r["drift_mae"] for r in rows]))
        ma_mae = float(np.mean([r["ma_rule_mae"] for r in rows]))
        best_base = min(last_mae, drift_mae, ma_mae)
        kronos_dir = float(np.nanmean([r["kronos_dir_acc"] for r in rows]))
        last_dir = float(np.nanmean([r["last_close_dir_acc"] for r in rows]))
        coverage = float(np.mean([r["kronos_p10_p90_coverage"] for r in rows]))
        beats = kronos_mae < best_base * 0.98  # require clear improvement
        model_table.append(
            {
                "model": model,
                "kronos_mae": kronos_mae,
                "best_baseline_mae": best_base,
                "last_close_mae": last_mae,
                "drift_mae": drift_mae,
                "ma_rule_mae": ma_mae,
                "mae_lift_vs_best_baseline_pct": (best_base - kronos_mae) / best_base * 100.0,
                "kronos_dir_acc": kronos_dir,
                "last_close_dir_acc": last_dir,
                "p10_p90_coverage": coverage,
                "calibration_ok": 0.70 <= coverage <= 0.90,
                "beats_baselines": beats,
                "infer_seconds_per_path": resource_profile.get(model, {}).get(
                    "infer_seconds_per_path"
                ),
                "peak_rss_mb": resource_profile.get(model, {}).get("infer_peak_rss_mb"),
            }
        )

    model_table.sort(key=lambda r: r["kronos_mae"])
    best = model_table[0]
    any_beats = any(r["beats_baselines"] for r in model_table)

    if any_beats:
        # Prefer best MAE among models that beat baselines and fit RAM budget.
        candidates = [
            r
            for r in model_table
            if r["beats_baselines"] and (r["peak_rss_mb"] or 0) < 7000
        ]
        chosen = candidates[0] if candidates else best
        recommendation = {
            "model": chosen["model"],
            "lookback": cfg.lookback,
            "horizon": (cfg.horizons or [12])[0],
            "label": "production_candidate",
            "reason": (
                f"Kronos-{chosen['model']} beat the best baseline MAE by "
                f"{chosen['mae_lift_vs_best_baseline_pct']:.1f}% on this protocol."
            ),
        }
    else:
        recommendation = {
            "model": best["model"],
            "lookback": cfg.lookback,
            "horizon": (cfg.horizons or [12])[0],
            "label": "experimental_or_defer",
            "reason": (
                "No Kronos variant clearly beat last-close / drift / MA baselines "
                "on MAE under this walk-forward protocol. Ship as experimental or defer."
            ),
        }

    return {
        "beats_baselines": any_beats,
        "model_table": model_table,
        "recommendation": recommendation,
        "notes": [
            "Evaluation is chronological walk-forward with no future leakage.",
            "Kronos percentile bands are from independent sample_count=1 paths.",
            "Target coverage for a nominal 10th-90th band is ~80%.",
            "Do not tune hyperparameters until the protocol itself is trusted.",
        ],
    }


def render_verdict_markdown(
    verdict: dict[str, Any],
    resource_profile: dict[str, Any],
    cfg: EvalConfig,
    quick: bool,
) -> str:
    lines = [
        "# Kronos Phase 0 Verdict",
        "",
        f"- Mode: `{'quick' if quick else 'full'}`",
        f"- Lookback: `{cfg.lookback}`",
        f"- Horizons: `{cfg.horizons}`",
        f"- Windows/cell: `{4 if quick else cfg.n_windows}`",
        f"- Paths/window: `{3 if quick else cfg.n_paths}`",
        f"- Device: `{cfg.device}`",
        "",
        "## Recommendation",
        "",
        f"- **Label:** `{verdict['recommendation']['label']}`",
        f"- **Model:** `Kronos-{verdict['recommendation']['model']}`",
        f"- **Lookback / horizon:** `{verdict['recommendation']['lookback']}` / `{verdict['recommendation']['horizon']}`",
        f"- **Reason:** {verdict['recommendation']['reason']}",
        "",
        "## Model comparison (mean over evaluated cells)",
        "",
        "| Model | Kronos MAE | Best baseline MAE | Lift % | DirAcc | P10-P90 cov | Beats? | s/path | Peak RSS MB |",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for row in verdict["model_table"]:
        lines.append(
            "| {model} | {kronos_mae:.4f} | {best_baseline_mae:.4f} | {mae_lift_vs_best_baseline_pct:.1f} | "
            "{kronos_dir_acc:.3f} | {p10_p90_coverage:.3f} | {beats} | {sec} | {rss} |".format(
                model=row["model"],
                kronos_mae=row["kronos_mae"],
                best_baseline_mae=row["best_baseline_mae"],
                mae_lift_vs_best_baseline_pct=row["mae_lift_vs_best_baseline_pct"],
                kronos_dir_acc=row["kronos_dir_acc"],
                p10_p90_coverage=row["p10_p90_coverage"],
                beats="yes" if row["beats_baselines"] else "no",
                sec=("" if row["infer_seconds_per_path"] is None else f"{row['infer_seconds_per_path']:.2f}"),
                rss=("" if row["peak_rss_mb"] is None else f"{row['peak_rss_mb']:.0f}"),
            )
        )

    lines.extend(["", "## Resource profile (CX33-like CPU)", ""])
    for model, prof in resource_profile.items():
        lines.append(
            f"- **{model}**: load {prof['load_seconds']:.1f}s / {prof['load_peak_rss_mb']:.0f} MB; "
            f"infer batch {prof['infer_batch_seconds']:.1f}s ({prof['infer_seconds_per_path']:.2f}s/path), "
            f"peak {prof['infer_peak_rss_mb']:.0f} MB"
        )

    lines.extend(["", "## Notes", ""])
    for note in verdict.get("notes", []):
        lines.append(f"- {note}")
    lines.append("")
    return "\n".join(lines)
