"""Pick provider by asset class. Never silently cross-broker."""

from __future__ import annotations

from app.services.market_data.base import MarketDataProvider
from app.services.market_data.binance import BinanceMarketDataProvider
from app.services.market_data.twelvedata import TwelveDataMarketDataProvider


def get_provider(asset_class: str) -> MarketDataProvider:
    key = (asset_class or "crypto").lower()
    if key == "crypto":
        return BinanceMarketDataProvider()
    if key in {"stock", "stocks", "equity", "forex", "fx"}:
        # stub: stocks/forex need a licensed provider before production
        return TwelveDataMarketDataProvider()
    raise ValueError(f"unsupported asset_class: {asset_class}")
