"""Simple forecast baselines for Kronos comparison."""

from __future__ import annotations

import numpy as np
import pandas as pd


def last_close_forecast(history: pd.DataFrame, horizon: int) -> np.ndarray:
    """Random-walk / last-close: repeat the final close for all future steps."""
    last = float(history["close"].iloc[-1])
    return np.full(horizon, last, dtype=np.float64)


def drift_forecast(history: pd.DataFrame, horizon: int, lookback: int = 64) -> np.ndarray:
    """Linear drift using mean close-to-close return over a recent window."""
    closes = history["close"].astype(float).to_numpy()
    window = closes[-lookback:] if len(closes) >= 2 else closes
    if len(window) < 2:
        return last_close_forecast(history, horizon)
    rets = np.diff(window) / np.clip(window[:-1], 1e-12, None)
    mean_ret = float(np.mean(rets))
    last = float(closes[-1])
    steps = np.arange(1, horizon + 1, dtype=np.float64)
    return last * np.power(1.0 + mean_ret, steps)


def moving_average_rule_forecast(
    history: pd.DataFrame,
    horizon: int,
    fast: int = 10,
    slow: int = 30,
    drift_lookback: int = 64,
) -> tuple[np.ndarray, int]:
    """MA rule: sign from fast vs slow MA; magnitude from recent |drift|.

    Returns (forecast_closes, direction) where direction is +1 / -1 / 0.
    """
    closes = history["close"].astype(float)
    if len(closes) < slow + 2:
        return last_close_forecast(history, horizon), 0

    fast_ma = closes.iloc[-fast:].mean()
    slow_ma = closes.iloc[-slow:].mean()
    if fast_ma > slow_ma:
        direction = 1
    elif fast_ma < slow_ma:
        direction = -1
    else:
        direction = 0

    window = closes.iloc[-drift_lookback:].to_numpy()
    rets = np.diff(window) / np.clip(window[:-1], 1e-12, None)
    mag = float(np.mean(np.abs(rets)))
    last = float(closes.iloc[-1])
    steps = np.arange(1, horizon + 1, dtype=np.float64)
    signed = direction * mag
    forecast = last * np.power(1.0 + signed, steps)
    return forecast, direction
