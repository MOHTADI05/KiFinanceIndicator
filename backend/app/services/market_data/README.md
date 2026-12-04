# Market data providers

All forecasting, indicators, and reports must consume the normalized DataFrame from
`MarketDataProvider.get_candles()`:

`timestamp (UTC), open, high, low, close, volume`

## Current adapters

| Provider | File | Asset class | Status |
|----------|------|-------------|--------|
| Binance public klines | `binance.py` | crypto | MVP |
| Twelve Data | `twelvedata.py` | stocks | stub |

## Adding a provider

1. Subclass `MarketDataProvider` in a new module.
2. Implement `name`, `search`, `get_candles`.
3. Normalize columns exactly; run `validate_candles`.
4. Wire selection by asset class in config (Phase 1+).

## Legal TODO

Before public launch, verify each provider's terms for **commercial display and
redistribution** of OHLCV / symbol metadata. Do not assume public endpoints
imply redistribution rights.
