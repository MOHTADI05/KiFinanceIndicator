"""Shared market analysis pipeline (live mode)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np

from app.core.config import get_settings
from app.services.direction import classify_direction
from app.services.horizon import horizon_for_timeframe
from app.services.indicators import compute_indicators
from app.services.kronos_forecast import run_forecast
from app.services.market_data.router import get_provider
from app.services.market_data.validator import TIMEFRAME_TO_SECONDS, validate_candles


def run_market_analysis(
    symbol: str,
    timeframe: str,
    asset_class: str = "crypto",
) -> dict[str, Any]:
    settings = get_settings()
    provider = get_provider(asset_class)
    horizon = horizon_for_timeframe(timeframe)
    lookback = settings.kronos_lookback

    seconds = TIMEFRAME_TO_SECONDS[timeframe]
    end = datetime.now(timezone.utc)
    # fetch extra candles for indicators + lookback
    need = max(lookback + horizon + 50, 200)
    start = end - timedelta(seconds=seconds * need * 2)

    fetched_at = datetime.now(timezone.utc)
    df = provider.get_candles(symbol.upper(), timeframe, start, end)
    validation = validate_candles(df, timeframe=timeframe)
    if not validation.ok or df.empty:
        return {
            "status": "failed",
            "error": "market data unavailable",
            "reason": validation.errors or ["empty frame"],
            "provider": provider.name,
            "fetched_at": fetched_at.isoformat(),
        }

    indicators = compute_indicators(df)
    forecast = run_forecast(df, timeframe, horizon=horizon)
    atr = None
    if indicators.get("status") == "ok":
        atr = indicators.get("atr_14")

    direction = classify_direction(
        last_close=forecast["last_close"],
        median_closes=np.asarray(forecast["median_close"], dtype=float),
        atr=float(atr) if atr is not None else None,
        path_end_closes=np.asarray(forecast["path_end_closes"], dtype=float),
    )

    report = {
        "status": "completed",
        "mode": "market",
        "symbol": symbol.upper(),
        "asset_class": asset_class,
        "timeframe": timeframe,
        "observed": {
            "indicators": indicators,
            "levels": (
                indicators.get("observed_levels")
                if indicators.get("status") == "ok"
                else None
            ),

            "label": "Observed on data",
        },
        "model_forecast": {
            **forecast,
            "label": "Model forecast (experimental)",
        },
        "direction": direction,
        "data_provenance": {
            "provider": provider.name,
            "provider_metadata": provider.get_provider_metadata(),
            "fetched_at": fetched_at.isoformat(),
            "candle_count": int(len(df)),
            "gaps": validation.gaps,
            "warnings": validation.warnings,
            "history_start": df["timestamp"].iloc[0].isoformat(),
            "history_end": df["timestamp"].iloc[-1].isoformat(),
        },
        "limitations": [
            "Kronos did not beat last-close baseline in Phase 0 validation on BTC/ETH.",
            "Forecast bands are not calibrated probabilities.",
            "Screenshot-derived prices are never treated as live truth (N/A in market mode).",
        ],
        "disclaimer": (
            "Not financial advice. No buy/sell signals, entries, stops, or profit claims. "
            "Observations and uncertain scenarios only."
        ),
    }
    return report
