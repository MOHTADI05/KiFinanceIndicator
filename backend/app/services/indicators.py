"""Technical indicators from OHLCV only — never fabricated."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def compute_indicators(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty or len(df) < 30:
        return {"status": "unavailable", "reason": "need at least 30 candles"}

    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    volume = df["volume"].astype(float)

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.clip(lower=1e-12)
    rsi = 100 - (100 / (1 + rs))

    ema12 = _ema(close, 12)
    ema26 = _ema(close, 26)
    macd = ema12 - ema26
    signal = _ema(macd, 9)
    hist = macd - signal

    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean() if len(close) >= 50 else None
    bb_std = close.rolling(20).std()
    bb_upper = sma20 + 2 * bb_std
    bb_lower = sma20 - 2 * bb_std

    tr = pd.concat(
        [
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = tr.rolling(14).mean()

    # VWAP approximation over the provided window
    typical = (high + low + close) / 3
    vwap = (typical * volume).cumsum() / volume.replace(0, np.nan).cumsum()

    last = close.iloc[-1]
    sma20_last = float(sma20.iloc[-1]) if pd.notna(sma20.iloc[-1]) else None
    trend = "sideways"
    if sma20_last is not None:
        if last > sma20_last * 1.002:
            trend = "bullish"
        elif last < sma20_last * 0.998:
            trend = "bearish"

    # crude swing levels from recent window
    window = df.tail(min(80, len(df)))
    support = float(window["low"].min())
    resistance = float(window["high"].max())

    def _last(s: pd.Series) -> float | None:
        v = s.iloc[-1]
        return float(v) if pd.notna(v) else None

    return {
        "status": "ok",
        "trend": trend,
        "rsi_14": _last(rsi),
        "macd": {
            "macd": _last(macd),
            "signal": _last(signal),
            "histogram": _last(hist),
        },
        "ema_12": _last(ema12),
        "ema_26": _last(ema26),
        "sma_20": sma20_last,
        "sma_50": float(sma50.iloc[-1]) if sma50 is not None and pd.notna(sma50.iloc[-1]) else None,
        "bollinger": {
            "upper": _last(bb_upper),
            "mid": sma20_last,
            "lower": _last(bb_lower),
        },
        "atr_14": _last(atr),
        "vwap": _last(vwap),
        "observed_levels": {
            "support": support,
            "resistance": resistance,
            "label": "observed_from_recent_window",
        },
        "last_close": float(last),
    }
