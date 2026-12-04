"""Twelve Data stub for later stock support.

TODO (pre-launch): verify Twelve Data commercial terms before enabling stocks.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from .base import MarketDataProvider


class TwelveDataMarketDataProvider(MarketDataProvider):
    """Placeholder stock provider. Not used in crypto MVP."""

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key

    @property
    def name(self) -> str:
        return "twelvedata"

    def search(self, query: str) -> list[dict[str, Any]]:
        raise NotImplementedError(
            "Twelve Data stock search is not implemented yet (Phase later)."
        )

    def get_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        raise NotImplementedError(
            "Twelve Data stock candles are not implemented yet (Phase later)."
        )
