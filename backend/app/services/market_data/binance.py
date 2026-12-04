"""Binance public market data adapter (crypto).

TODO (pre-launch): verify Binance API terms for commercial display /
redistribution of kline data before public launch.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

from .base import MarketDataProvider

BINANCE_SPOT_BASE = "https://api.binance.com"
BINANCE_INTERVALS = {
    "1m": "1m",
    "3m": "3m",
    "5m": "5m",
    "15m": "15m",
    "30m": "30m",
    "1h": "1h",
    "2h": "2h",
    "4h": "4h",
    "6h": "6h",
    "8h": "8h",
    "12h": "12h",
    "1d": "1d",
    "1w": "1w",
}


class BinanceMarketDataProvider(MarketDataProvider):
    """Public Binance Spot klines. Easy to mirror for Kraken/Coinbase later."""

    def __init__(
        self,
        base_url: str = BINANCE_SPOT_BASE,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._exchange_info_cache: list[dict[str, Any]] | None = None

    @property
    def name(self) -> str:
        return "binance"

    def search(self, query: str) -> list[dict[str, Any]]:
        q = (query or "").strip().upper().replace("/", "").replace("-", "")
        if not q:
            return []

        symbols = self._load_symbols()
        hits: list[dict[str, Any]] = []
        for item in symbols:
            symbol = item["symbol"]
            base = item["baseAsset"]
            quote = item["quoteAsset"]
            if (
                q in symbol
                or q in base
                or q == f"{base}{quote}"
                or q == f"{base}/{quote}"
            ):
                hits.append(
                    {
                        "symbol": symbol,
                        "base": base,
                        "quote": quote,
                        "asset_class": "crypto",
                        "display_name": f"{base}/{quote}",
                        "provider": self.name,
                    }
                )
        # Prefer USDT pairs when equally matching.
        hits.sort(key=lambda h: (0 if h["quote"] == "USDT" else 1, h["symbol"]))
        return hits[:50]

    def get_supported_timeframes(self) -> list[str]:
        return list(BINANCE_INTERVALS.keys())

    def get_latest_price(self, symbol: str) -> dict[str, Any]:
        payload = self._get_json("/api/v3/ticker/price", {"symbol": symbol.upper()})
        return {
            "symbol": payload.get("symbol"),
            "price": float(payload["price"]),
            "provider": self.name,
        }

    def get_provider_metadata(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "venue": "binance_spot",
            "asset_class": "crypto",
            "license_todo": "verify Binance commercial display/redistribution ToS before launch",
        }

    def get_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> pd.DataFrame:
        interval = BINANCE_INTERVALS.get(timeframe)
        if interval is None:
            raise ValueError(f"unsupported timeframe for Binance: {timeframe}")

        start_utc = _ensure_utc(start)
        end_utc = _ensure_utc(end)
        if end_utc <= start_utc:
            raise ValueError("end must be after start")

        start_ms = int(start_utc.timestamp() * 1000)
        end_ms = int(end_utc.timestamp() * 1000)

        rows: list[list[Any]] = []
        cursor = start_ms
        # Binance max 1000 klines per request.
        while cursor < end_ms:
            batch = self._get_json(
                "/api/v3/klines",
                {
                    "symbol": symbol.upper(),
                    "interval": interval,
                    "startTime": cursor,
                    "endTime": end_ms,
                    "limit": 1000,
                },
            )
            if not batch:
                break
            rows.extend(batch)
            last_open = int(batch[-1][0])
            next_cursor = last_open + 1
            if next_cursor <= cursor:
                break
            cursor = next_cursor
            if len(batch) < 1000:
                break

        if not rows:
            return pd.DataFrame(
                columns=["timestamp", "open", "high", "low", "close", "volume"]
            )

        frame = pd.DataFrame(
            rows,
            columns=[
                "open_time",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "close_time",
                "quote_volume",
                "trades",
                "taker_buy_base",
                "taker_buy_quote",
                "ignore",
            ],
        )
        out = pd.DataFrame(
            {
                "timestamp": pd.to_datetime(frame["open_time"], unit="ms", utc=True),
                "open": pd.to_numeric(frame["open"], errors="coerce"),
                "high": pd.to_numeric(frame["high"], errors="coerce"),
                "low": pd.to_numeric(frame["low"], errors="coerce"),
                "close": pd.to_numeric(frame["close"], errors="coerce"),
                "volume": pd.to_numeric(frame["volume"], errors="coerce"),
            }
        )
        out = out.drop_duplicates(subset=["timestamp"]).sort_values("timestamp")
        out = out[(out["timestamp"] >= start_utc) & (out["timestamp"] <= end_utc)]
        return out.reset_index(drop=True)

    def _load_symbols(self) -> list[dict[str, Any]]:
        if self._exchange_info_cache is not None:
            return self._exchange_info_cache
        payload = self._get_json("/api/v3/exchangeInfo", {})
        symbols = [
            s
            for s in payload.get("symbols", [])
            if s.get("status") == "TRADING" and s.get("isSpotTradingAllowed", True)
        ]
        self._exchange_info_cache = symbols
        return symbols

    def _get_json(self, path: str, params: dict[str, Any]) -> Any:
        query = urlencode(params)
        url = f"{self._base_url}{path}"
        if query:
            url = f"{url}?{query}"
        last_error: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                req = Request(url, headers={"User-Agent": "ChartDetector-Kronos/0.1"})
                with urlopen(req, timeout=self._timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                time.sleep(0.5 * (attempt + 1))
        raise RuntimeError(f"Binance request failed for {path}: {last_error}")


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)
