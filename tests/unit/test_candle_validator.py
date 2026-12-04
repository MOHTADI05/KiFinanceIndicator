"""Unit tests for OHLCV candle validation."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.services.market_data.validator import validate_candles


def _frame(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def test_valid_candles_ok() -> None:
    df = _frame(
        [
            {
                "timestamp": "2024-01-01T00:00:00Z",
                "open": 100,
                "high": 110,
                "low": 90,
                "close": 105,
                "volume": 1.5,
            },
            {
                "timestamp": "2024-01-01T01:00:00Z",
                "open": 105,
                "high": 112,
                "low": 104,
                "close": 108,
                "volume": 2.0,
            },
        ]
    )
    result = validate_candles(df, timeframe="1h")
    assert result.ok
    assert result.candle_count == 2
    assert result.errors == []


def test_rejects_ohlc_inconsistency() -> None:
    df = _frame(
        [
            {
                "timestamp": "2024-01-01T00:00:00Z",
                "open": 100,
                "high": 90,  # high < open
                "low": 80,
                "close": 85,
                "volume": 1,
            }
        ]
    )
    result = validate_candles(df)
    assert not result.ok
    assert any("OHLC" in e for e in result.errors)


def test_detects_gaps() -> None:
    df = _frame(
        [
            {
                "timestamp": "2024-01-01T00:00:00Z",
                "open": 1,
                "high": 2,
                "low": 0.5,
                "close": 1.5,
                "volume": 1,
            },
            {
                "timestamp": "2024-01-01T03:00:00Z",  # 3h gap on 1h series
                "open": 1.5,
                "high": 2.5,
                "low": 1.2,
                "close": 2.0,
                "volume": 1,
            },
        ]
    )
    result = validate_candles(df, timeframe="1h")
    assert result.ok  # gaps warn by default
    assert len(result.gaps) == 1
    assert result.warnings


def test_rejects_duplicates_and_negatives() -> None:
    df = _frame(
        [
            {
                "timestamp": "2024-01-01T00:00:00Z",
                "open": 1,
                "high": 2,
                "low": 0.5,
                "close": 1.5,
                "volume": -1,
            },
            {
                "timestamp": "2024-01-01T00:00:00Z",
                "open": 1,
                "high": 2,
                "low": 0.5,
                "close": 1.5,
                "volume": 1,
            },
        ]
    )
    result = validate_candles(df)
    assert not result.ok
    assert any("duplicate" in e for e in result.errors)
    assert any("negative" in e for e in result.errors)


def test_empty_frame() -> None:
    result = validate_candles(pd.DataFrame())
    assert not result.ok
    assert "empty" in result.errors[0]
