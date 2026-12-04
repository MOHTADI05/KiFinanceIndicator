"""Abstract market data provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

import pandas as pd

REQUIRED_CANDLE_COLUMNS = ("timestamp", "open", "high", "low", "close", "volume")


class MarketDataProvider(ABC):
    """Fetch and normalize OHLCV data for a single venue/provider."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable provider identifier used in reports and caches."""

    @abstractmethod
    def search(self, query: str) -> list[dict[str, Any]]:
        """Return symbol search hits as plain dicts.

        Expected keys (when available): symbol, base, quote, asset_class, display_name.
        """

    @abstractmethod
    def get_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        """Return OHLCV candles with columns:

        timestamp (UTC tz-aware), open, high, low, close, volume
        """

    # Aliases / extensions used by the market router (same implementations).
    def search_instruments(self, query: str) -> list[dict[str, Any]]:
        return self.search(query)

    def get_historical_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        return self.get_candles(symbol, timeframe, start, end)

    def get_latest_price(self, symbol: str) -> dict[str, Any]:
        raise NotImplementedError(f"{self.name}: get_latest_price not implemented")

    def get_supported_timeframes(self) -> list[str]:
        raise NotImplementedError(f"{self.name}: get_supported_timeframes not implemented")

    def get_provider_metadata(self) -> dict[str, Any]:
        return {"name": self.name, "license_todo": "verify commercial ToS before launch"}
