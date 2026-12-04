"""Unit tests for forecast baselines."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.kronos_eval.baselines import (
    drift_forecast,
    last_close_forecast,
    moving_average_rule_forecast,
)


def _hist(n: int = 80) -> pd.DataFrame:
    closes = [100 + i * 0.5 for i in range(n)]
    return pd.DataFrame(
        {
            "close": closes,
            "open": closes,
            "high": [c + 1 for c in closes],
            "low": [c - 1 for c in closes],
            "volume": [1.0] * n,
        }
    )


def test_last_close_flat() -> None:
    hist = _hist()
    pred = last_close_forecast(hist, horizon=5)
    assert len(pred) == 5
    assert all(abs(x - hist["close"].iloc[-1]) < 1e-9 for x in pred)


def test_drift_and_ma_shapes() -> None:
    hist = _hist()
    drift = drift_forecast(hist, horizon=4)
    ma, direction = moving_average_rule_forecast(hist, horizon=4)
    assert len(drift) == 4
    assert len(ma) == 4
    assert direction in (-1, 0, 1)
