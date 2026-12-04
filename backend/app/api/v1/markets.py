"""Market search and candles — crypto via Binance today."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.auth import AuthUser, get_current_user
from app.services.horizon import horizon_for_timeframe
from app.services.market_data.router import get_provider
from app.services.market_data.validator import validate_candles

router = APIRouter(prefix="/markets", tags=["markets"])


@router.get("/search")
def search_markets(
    q: str = Query(min_length=1),
    asset_class: str = Query(default="crypto"),
    _user: AuthUser = Depends(get_current_user),
) -> dict:
    try:
        provider = get_provider(asset_class)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        hits = provider.search(q)
    except NotImplementedError as exc:
        raise HTTPException(
            status_code=501,
            detail=f"{provider.name} not implemented for {asset_class}: {exc}",
        ) from exc
    return {
        "provider": provider.name,
        "asset_class": asset_class,
        "results": hits,
        "disclaimer": "Not financial advice. Provider ToS must be verified before commercial use.",
    }


@router.get("/candles")
def get_candles(
    symbol: str,
    timeframe: str = "1h",
    asset_class: str = "crypto",
    limit: int = Query(default=300, ge=10, le=2000),
    _user: AuthUser = Depends(get_current_user),
) -> dict:
    try:
        provider = get_provider(asset_class)
        _ = horizon_for_timeframe(timeframe)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    end = datetime.now(UTC)
    # rough lookback window; exact calendar span depends on timeframe
    start = end - timedelta(days=max(14, limit))
    try:
        df = provider.get_candles(symbol, timeframe, start, end)
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"provider error: {exc}") from exc

    if len(df) > limit:
        df = df.iloc[-limit:].reset_index(drop=True)

    validation = validate_candles(df, timeframe=timeframe)
    if not validation.ok:
        return {
            "status": "unavailable",
            "reason": validation.errors,
            "provider": provider.name,
            "fetched_at": datetime.now(UTC).isoformat(),
        }

    rows = [
        {
            "timestamp": r.timestamp.isoformat(),
            "open": float(r.open),
            "high": float(r.high),
            "low": float(r.low),
            "close": float(r.close),
            "volume": float(r.volume),
        }
        for r in df.itertuples(index=False)
    ]
    return {
        "provider": provider.name,
        "symbol": symbol,
        "timeframe": timeframe,
        "asset_class": asset_class,
        "fetched_at": datetime.now(UTC).isoformat(),
        "candle_count": len(rows),
        "gaps": validation.gaps,
        "warnings": validation.warnings,
        "candles": rows,
        "disclaimer": "Not financial advice. Observations only.",
    }
