# Order placement logic — builds payloads and calls the client.

from __future__ import annotations

from typing import Any

from bot.client import BinanceClient
from bot.logging_config import setup_logging

logger = setup_logging()
_log = logger.getChild("orders")

# Time-in-force for LIMIT orders
DEFAULT_TIF = "GTC"


def _build_base(symbol: str, side: str, quantity: float) -> dict:
    return {
        "symbol": symbol,
        "side": side,
        "quantity": quantity,
    }


def place_market_order(client: BinanceClient, symbol: str, side: str, quantity: float) -> dict:
    """Place a MARKET order."""
    params = _build_base(symbol, side, quantity)
    params["type"] = "MARKET"
    _log.info("Building MARKET order: %s", params)
    return client.place_order(**params)


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = DEFAULT_TIF,
) -> dict:
    """Place a LIMIT order."""
    params = _build_base(symbol, side, quantity)
    params.update({"type": "LIMIT", "price": price, "timeInForce": time_in_force})
    _log.info("Building LIMIT order: %s", params)
    return client.place_order(**params)


def place_stop_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
) -> dict:
    """Place a STOP_MARKET order (bonus order type)."""
    params = _build_base(symbol, side, quantity)
    params.update({"type": "STOP_MARKET", "stopPrice": stop_price})
    _log.info("Building STOP_MARKET order: %s", params)
    return client.place_order(**params)


def format_order_response(response: dict[str, Any]) -> str:
    """Return a human-readable summary of an order response."""
    lines = [
        "─" * 48,
        "  ORDER RESPONSE",
        "─" * 48,
        f"  Order ID    : {response.get('orderId', 'N/A')}",
        f"  Symbol      : {response.get('symbol', 'N/A')}",
        f"  Side        : {response.get('side', 'N/A')}",
        f"  Type        : {response.get('type', 'N/A')}",
        f"  Status      : {response.get('status', 'N/A')}",
        f"  Orig Qty    : {response.get('origQty', 'N/A')}",
        f"  Exec Qty    : {response.get('executedQty', 'N/A')}",
        f"  Avg Price   : {response.get('avgPrice') or response.get('price') or 'N/A'}",
        f"  Time in F.  : {response.get('timeInForce', 'N/A')}",
        f"  Created At  : {response.get('updateTime', 'N/A')}",
        "─" * 48,
    ]
    return "\n".join(lines)
