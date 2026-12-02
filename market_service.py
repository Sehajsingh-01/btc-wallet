"""Market data service for fetching live Bitcoin prices and historical charts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
import requests

SUPPORTED_CURRENCIES = ("USD", "INR", "EUR", "GBP")
CURRENCY_SYMBOLS = {
    "USD": "$",
    "INR": "₹",
    "EUR": "€",
    "GBP": "£",
}

DEFAULT_TIMEOUT = 8


@dataclass(frozen=True)
class MarketSnapshot:
    """Live Bitcoin market snapshot across supported fiat currencies."""

    prices: dict[str, float]
    change_24h: dict[str, float]
    market_cap_usd: float | None
    volume_24h_usd: float | None
    source: str
    updated_at: str


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def fetch_btc_prices(session: requests.Session | None = None) -> MarketSnapshot:
    """Fetch live BTC spot rates and 24h metrics with multi-provider fallback."""
    client = session or requests
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # 1. Primary: CoinGecko (provides spot + 24h change + market cap + volume)
    try:
        resp = client.get(
            "https://api.coingecko.com/api/v3/simple/price",
            params={
                "ids": "bitcoin",
                "vs_currencies": "usd,inr,eur,gbp",
                "include_24hr_change": "true",
                "include_24hr_vol": "true",
                "include_market_cap": "true",
            },
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        btc = resp.json().get("bitcoin", {})
        if btc.get("usd"):
            return MarketSnapshot(
                prices={
                    "USD": _safe_float(btc.get("usd")),
                    "INR": _safe_float(btc.get("inr")),
                    "EUR": _safe_float(btc.get("eur")),
                    "GBP": _safe_float(btc.get("gbp")),
                },
                change_24h={
                    "USD": _safe_float(btc.get("usd_24h_change")),
                    "INR": _safe_float(btc.get("inr_24h_change")),
                    "EUR": _safe_float(btc.get("eur_24h_change")),
                    "GBP": _safe_float(btc.get("gbp_24h_change")),
                },
                market_cap_usd=_safe_float(btc.get("usd_market_cap")) or None,
                volume_24h_usd=_safe_float(btc.get("usd_24h_vol")) or None,
                source="CoinGecko",
                updated_at=timestamp,
            )
    except Exception:
        pass

    # 2. Secondary: Coinbase Exchange Rates (original app provider)
    try:
        resp = client.get(
            "https://api.coinbase.com/v2/exchange-rates",
            params={"currency": "BTC"},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        rates = resp.json().get("data", {}).get("rates", {})
        if rates.get("USD"):
            return MarketSnapshot(
                prices={c: _safe_float(rates.get(c)) for c in SUPPORTED_CURRENCIES},
                change_24h={c: 0.0 for c in SUPPORTED_CURRENCIES},
                market_cap_usd=None,
                volume_24h_usd=None,
                source="Coinbase",
                updated_at=timestamp,
            )
    except Exception:
        pass

    # 3. Tertiary: Blockchain.info ticker
    try:
        resp = client.get("https://blockchain.info/ticker", timeout=DEFAULT_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        if data.get("USD"):
            return MarketSnapshot(
                prices={
                    c: _safe_float(data.get(c, {}).get("last"))
                    for c in SUPPORTED_CURRENCIES
                },
                change_24h={c: 0.0 for c in SUPPORTED_CURRENCIES},
                market_cap_usd=None,
                volume_24h_usd=None,
                source="Blockchain.info",
                updated_at=timestamp,
            )
    except Exception:
        pass

    return MarketSnapshot(
        prices={c: 0.0 for c in SUPPORTED_CURRENCIES},
        change_24h={c: 0.0 for c in SUPPORTED_CURRENCIES},
        market_cap_usd=None,
        volume_24h_usd=None,
        source="Offline Fallback",
        updated_at=timestamp,
    )


def fetch_btc_price_history(
    days: int = 7,
    currency: str = "USD",
    session: requests.Session | None = None,
) -> list[dict[str, Any]]:
    """Fetch historical BTC price points for charting."""
    client = session or requests
    vs = currency.lower() if currency.upper() in SUPPORTED_CURRENCIES else "usd"

    try:
        resp = client.get(
            "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart",
            params={"vs_currency": vs, "days": str(days)},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        prices = resp.json().get("prices", [])
        if prices:
            return [
                {
                    "timestamp": datetime.fromtimestamp(ts / 1000, tz=timezone.utc),
                    "price": round(float(val), 2),
                }
                for ts, val in prices
            ]
    except Exception:
        pass

    # Fallback: Blockchain.info USD historical chart
    try:
        timespan = f"{max(1, int(days))}days"
        resp = client.get(
            "https://api.blockchain.info/charts/market-price",
            params={"timespan": timespan, "format": "json"},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        values = resp.json().get("values", [])
        if values:
            return [
                {
                    "timestamp": datetime.fromtimestamp(item["x"], tz=timezone.utc),
                    "price": round(float(item["y"]), 2),
                }
                for item in values
            ]
    except Exception:
        pass

    return []


def format_fiat(amount: float, currency: str = "USD") -> str:
    """Format a fiat amount with currency symbol."""
    symbol = CURRENCY_SYMBOLS.get(currency.upper(), "$")
    return f"{symbol}{amount:,.2f}"
