"""Kronos-mini forecast wrapper. Paths via repeated sample_count=1."""

from __future__ import annotations

import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from app.core.config import get_settings
from app.services.market_data.validator import TIMEFRAME_TO_SECONDS

_lock = threading.Lock()
_bundle: Any = None


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _ensure_imports() -> None:
    root = _repo_root()
    research = root / "research"
    vendor = research / "vendor" / "kronos"
    for p in (str(root), str(research), str(vendor)):
        if p not in sys.path:
            sys.path.insert(0, p)


def get_bundle() -> Any:
    global _bundle
    if _bundle is not None:
        return _bundle
    with _lock:
        if _bundle is not None:
            return _bundle
        _ensure_imports()
        from research.kronos_eval.kronos_runner import load_kronos

        settings = get_settings()
        _bundle = load_kronos(settings.kronos_model, device=settings.kronos_device)
        return _bundle


def future_timestamps(last_ts: pd.Timestamp, timeframe: str, horizon: int) -> pd.Series:
    seconds = TIMEFRAME_TO_SECONDS.get(timeframe)
    if seconds is None:
        raise ValueError(f"unknown timeframe: {timeframe}")
    ts = pd.Timestamp(last_ts)
    start = ts.tz_convert("UTC") if ts.tzinfo else ts.tz_localize("UTC")
    stamps = [
        start + timedelta(seconds=seconds * (i + 1)) for i in range(horizon)
    ]
    return pd.Series(stamps)


def run_forecast(df: pd.DataFrame, timeframe: str, horizon: int | None = None) -> dict[str, Any]:
    settings = get_settings()
    from research.kronos_eval.baselines import drift_forecast, last_close_forecast
    from research.kronos_eval.kronos_runner import path_percentiles, sample_close_paths

    from app.services.horizon import horizon_for_timeframe

    h = horizon if horizon is not None else horizon_for_timeframe(timeframe)
    lookback = min(len(df), settings.kronos_lookback)
    hist = df.iloc[-lookback:].copy()
    y_ts = future_timestamps(hist["timestamp"].iloc[-1], timeframe, h)

    bundle = get_bundle()
    n_paths = max(1, settings.kronos_n_paths)
    # shortcut: fewer paths in API sync path for latency; upgrade when worker always-on
    if n_paths > 5:
        n_paths = 5

    paths = sample_close_paths(
        bundle,
        hist,
        y_ts,
        n_paths=n_paths,
        temperature=0.6,
        top_p=0.9,
    )
    bands = path_percentiles(paths)

    # OHLC proxy: use close path for all; high/low from p90/p10 of closes per step
    candles = []
    for i, ts in enumerate(y_ts):
        mid = float(bands["p50"][i])
        lo = float(bands["p10"][i])
        hi = float(bands["p90"][i])
        candles.append(
            {
                "timestamp": pd.Timestamp(ts).isoformat(),
                "open": mid,
                "high": max(hi, mid),
                "low": min(lo, mid),
                "close": mid,
            }
        )

    last_close = float(hist["close"].iloc[-1])
    baseline_last = last_close_forecast(hist, h)
    baseline_drift = drift_forecast(hist, h)

    return {
        "model": bundle.model_id,
        "model_key": bundle.key,
        "experimental": settings.kronos_experimental,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "lookback": lookback,
        "horizon": h,
        "n_paths": n_paths,
        "calibration_note": (
            "Percentile bands are empirical path quantiles, not calibrated probabilities "
            "(Phase 0 coverage was well below ~80%)."
        ),
        "median_close": bands["p50"].tolist(),
        "p10_close": bands["p10"].tolist(),
        "p90_close": bands["p90"].tolist(),
        "path_end_closes": paths[:, -1].tolist(),
        "candles": candles,
        "expected_price_range": {
            "low": float(np.min(bands["p10"])),
            "high": float(np.max(bands["p90"])),
        },
        "baselines": {
            "last_close": baseline_last.tolist(),
            "drift": baseline_drift.tolist(),
        },
        "last_close": last_close,
        "quality_label": "experimental" if settings.kronos_experimental else "ungated",
    }
