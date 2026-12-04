"""Candle DataFrame validation and gap detection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from .base import REQUIRED_CANDLE_COLUMNS

TIMEFRAME_TO_SECONDS: dict[str, int] = {
    "1m": 60,
    "3m": 180,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "2h": 7200,
    "4h": 14400,
    "6h": 21600,
    "8h": 28800,
    "12h": 43200,
    "1d": 86400,
    "1w": 604800,
}


@dataclass
class CandleValidationResult:
    ok: bool
    candle_count: int
    gaps: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "candle_count": self.candle_count,
            "gaps": self.gaps,
            "errors": self.errors,
            "warnings": self.warnings,
        }


def validate_candles(
    df: pd.DataFrame,
    timeframe: str | None = None,
    *,
    reject_on_gaps: bool = False,
    max_gap_multiple: float = 1.5,
) -> CandleValidationResult:
    """Validate normalized OHLCV frames.

    Checks: required columns, sorted UTC timestamps, no duplicates,
    OHLC consistency, non-negative / non-NaN values, optional gap detection.
    """
    errors: list[str] = []
    warnings: list[str] = []
    gaps: list[dict[str, Any]] = []

    if df is None or df.empty:
        return CandleValidationResult(
            ok=False,
            candle_count=0,
            errors=["empty or missing candle frame"],
        )

    missing = [c for c in REQUIRED_CANDLE_COLUMNS if c not in df.columns]
    if missing:
        return CandleValidationResult(
            ok=False,
            candle_count=len(df),
            errors=[f"missing columns: {missing}"],
        )

    work = df[list(REQUIRED_CANDLE_COLUMNS)].copy()
    candle_count = len(work)

    ts = pd.to_datetime(work["timestamp"], utc=True, errors="coerce")
    if ts.isna().any():
        errors.append("one or more timestamps are unparseable")

    if not ts.is_monotonic_increasing:
        errors.append("timestamps are not strictly sorted ascending")

    if ts.duplicated().any():
        errors.append("duplicate timestamps present")

    numeric_cols = ["open", "high", "low", "close", "volume"]
    for col in numeric_cols:
        series = pd.to_numeric(work[col], errors="coerce")
        if series.isna().any():
            errors.append(f"NaN or non-numeric values in {col}")
        if (series < 0).any():
            errors.append(f"negative values in {col}")
        work[col] = series

    ohlc_ok = (
        (work["low"] <= work["open"])
        & (work["open"] <= work["high"])
        & (work["low"] <= work["close"])
        & (work["close"] <= work["high"])
        & (work["low"] <= work["high"])
    )
    if (~ohlc_ok).any():
        bad = int((~ohlc_ok).sum())
        errors.append(f"OHLC consistency failed on {bad} candle(s)")

    if timeframe:
        expected = TIMEFRAME_TO_SECONDS.get(timeframe)
        if expected is None:
            warnings.append(f"unknown timeframe for gap detection: {timeframe}")
        elif candle_count >= 2 and not ts.isna().all():
            deltas = ts.diff().dt.total_seconds().iloc[1:]
            threshold = expected * max_gap_multiple
            gap_mask = deltas > threshold
            for idx in np.flatnonzero(gap_mask.to_numpy()):
                # idx is position in deltas (starts at row 1)
                row = idx + 1
                gaps.append(
                    {
                        "from": ts.iloc[row - 1].isoformat(),
                        "to": ts.iloc[row].isoformat(),
                        "delta_seconds": float(deltas.iloc[idx]),
                        "expected_seconds": expected,
                    }
                )
            if gaps:
                msg = f"detected {len(gaps)} gap(s) for timeframe {timeframe}"
                if reject_on_gaps:
                    errors.append(msg)
                else:
                    warnings.append(msg)

    ok = len(errors) == 0
    return CandleValidationResult(
        ok=ok,
        candle_count=candle_count,
        gaps=gaps,
        errors=errors,
        warnings=warnings,
    )
