import numpy as np
import pandas as pd

from app.services.direction import classify_direction
from app.services.indicators import compute_indicators


def _ohlcv(n: int = 80) -> pd.DataFrame:
    close = np.linspace(100, 110, n) + np.sin(np.linspace(0, 4, n))
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC"),
            "open": close,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "volume": np.full(n, 10.0),
        }
    )


def test_indicators_ok() -> None:
    out = compute_indicators(_ohlcv())
    assert out["status"] == "ok"
    assert out["rsi_14"] is not None
    assert "support" in out["observed_levels"]


def test_direction_neutral_small_move() -> None:
    last = 100.0
    median = np.array([100.05, 100.08, 100.1])
    out = classify_direction(last, median, atr=2.0)
    assert out["outlook"] in {"neutral", "bullish"}
    assert "buy" not in out["disclaimer"].lower() or "not" in out["disclaimer"].lower()


def test_direction_bullish() -> None:
    last = 100.0
    median = np.array([101.0, 102.0, 103.0])
    out = classify_direction(last, median, atr=0.5, path_end_closes=np.array([103, 104, 102]))
    assert out["outlook"] == "bullish"
    assert out["positive_path_share"] == 1.0
