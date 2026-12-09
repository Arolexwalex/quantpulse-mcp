import logging
import math
import time
import httpx
from mcp.server.mcpserver import MCPServer

# Keep httpx quiet so stdio transport stays clean
logging.getLogger("httpx").setLevel(logging.WARNING)

mcp = MCPServer("QuantPulse Market Tools")

CACHE_TTL_SECONDS = 120.0
_PRICE_CACHE: dict[tuple[str, str], tuple[float, list[float]]] = {}


def clear_price_cache() -> None:
    """Reset the in-memory price cache (useful for testing)."""
    _PRICE_CACHE.clear()


def _fetch_closes(ticker: str, range_period: str) -> tuple[list[float] | None, str | None]:
    """Internal helper to fetch and validate daily closing prices with TTL caching."""
    clean_ticker = ticker.strip().upper()
    if not clean_ticker:
        return None, "ticker cannot be empty."

    allowed_ranges = {"5d", "1mo", "3mo", "6mo", "1y"}
    clean_range = range_period.strip()
    if clean_range not in allowed_ranges:
        return None, f"Invalid range_period '{range_period}'. Allowed: {sorted(allowed_ranges)}"

    cache_key = (clean_ticker, clean_range)
    now = time.monotonic()
    cached = _PRICE_CACHE.get(cache_key)
    if cached is not None:
        expires_at, cached_closes = cached
        if now < expires_at:
            return list(cached_closes), None
        _PRICE_CACHE.pop(cache_key, None)

    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{clean_ticker}"
    params = {"range": clean_range, "interval": "1d"}
    headers = {"User-Agent": "Mozilla/5.0"}

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            payload = response.json()
    except httpx.TimeoutException:
        return None, f"Timeout fetching data for {clean_ticker}."
    except httpx.HTTPStatusError as exc:
        return None, f"HTTP {exc.response.status_code} error for {clean_ticker}."
    except httpx.HTTPError:
        return None, f"Network error while fetching data for {clean_ticker}."
    except ValueError:
        return None, f"Invalid JSON received for {clean_ticker}."

    chart = payload.get("chart", {})
    if chart.get("error"):
        return None, chart["error"].get("description", "Upstream chart error.")

    results = chart.get("result") or []
    if not results:
        return None, f"No market data found for '{clean_ticker}'."

    quotes = results[0].get("indicators", {}).get("quote", [{}])[0]
    closes = [round(float(c), 4) for c in (quotes.get("close") or []) if c is not None and float(c) > 0]

    if len(closes) < 2:
        return None, f"Not enough valid price points for '{clean_ticker}'."

    _PRICE_CACHE[cache_key] = (now + CACHE_TTL_SECONDS, list(closes))
    return closes, None


@mcp.tool()
def percentage_return(start_price: float, end_price: float) -> dict:
    """Calculate the percentage return between a starting price and an ending price."""
    if start_price <= 0:
        return {"error": "start_price must be greater than 0."}

    change = end_price - start_price
    pct_return = (change / start_price) * 100

    return {
        "start_price": start_price,
        "end_price": end_price,
        "absolute_change": round(change, 4),
        "percentage_return": round(pct_return, 4),
    }


@mcp.tool()
def get_price_history(ticker: str, range_period: str = "1mo") -> dict:
    """Fetch recent daily closing prices and period return for a ticker (e.g., AAPL, MSFT, BTC-USD)."""
    closes, err = _fetch_closes(ticker, range_period)
    if err:
        return {"error": err}

    assert closes is not None
    clean_ticker = ticker.strip().upper()

    return {
        "ticker": clean_ticker,
        "range": range_period.strip(),
        "data_points": len(closes),
        "first_close": closes[0],
        "latest_close": closes[-1],
        "period_return_pct": round(((closes[-1] - closes[0]) / closes[0]) * 100, 4),
        "recent_closes": closes[-5:],
    }


@mcp.tool()
def volatility_summary(ticker: str, range_period: str = "3mo") -> dict:
    """Calculate daily return volatility (std dev %) and max drawdown (%) over a price history range."""
    closes, err = _fetch_closes(ticker, range_period)
    if err:
        return {"error": err}

    assert closes is not None
    clean_ticker = ticker.strip().upper()

    daily_returns = [
        (closes[i] - closes[i - 1]) / closes[i - 1]
        for i in range(1, len(closes))
    ]

    mean_ret = sum(daily_returns) / len(daily_returns)
    variance = sum((r - mean_ret) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
    daily_vol_pct = math.sqrt(variance) * 100

    peak = closes[0]
    max_drawdown_pct = 0.0
    for price in closes:
        if price > peak:
            peak = price
        drawdown = ((price - peak) / peak) * 100
        if drawdown < max_drawdown_pct:
            max_drawdown_pct = drawdown

    return {
        "ticker": clean_ticker,
        "range": range_period.strip(),
        "observations": len(closes),
        "daily_return_volatility_pct": round(daily_vol_pct, 4),
        "max_drawdown_pct": round(max_drawdown_pct, 4),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
