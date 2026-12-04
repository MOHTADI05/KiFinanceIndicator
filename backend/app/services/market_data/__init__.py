"""Normalized market data providers.

TODO (pre-launch): verify each provider's terms of service for commercial
display and redistribution of OHLCV data before public launch.
"""

from .base import MarketDataProvider
from .binance import BinanceMarketDataProvider
from .twelvedata import TwelveDataMarketDataProvider
from .validator import CandleValidationResult, validate_candles

__all__ = [
    "BinanceMarketDataProvider",
    "CandleValidationResult",
    "MarketDataProvider",
    "TwelveDataMarketDataProvider",
    "validate_candles",
]
