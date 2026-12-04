"""Configurable forecast horizon defaults (not proven optimal)."""

from __future__ import annotations

DEFAULT_HORIZONS: dict[str, int] = {
    "1m": 12,
    "5m": 12,
    "15m": 8,
    "30m": 8,
    "1h": 6,
    "4h": 4,
    "1d": 5,
    "1w": 4,
}


def horizon_for_timeframe(timeframe: str) -> int:
    if timeframe not in DEFAULT_HORIZONS:
        raise ValueError(f"unsupported timeframe for horizon: {timeframe}")
    return DEFAULT_HORIZONS[timeframe]
