#!/usr/bin/env python3

# Trading Bot CLI — Binance Futures Testnet
# Usage: python cli.py --help


from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logging
from bot.orders import (
    format_order_response,
    place_limit_order,
    place_market_order,
    place_stop_market_order,
)
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

load_dotenv()
logger = setup_logging()
_log = logger.getChild("cli")


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _print(msg: str) -> None:
    print(msg)
    _log.debug(msg)


def _success(msg: str) -> None:
    print(f"\n{msg}")
    _log.info("SUCCESS: %s", msg)


def _failure(msg: str) -> None:
    print(f"\n{msg}", file=sys.stderr)
    _log.error("FAILURE: %s", msg)


def _get_client() -> BinanceClient:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        _failure(
            "BINANCE_API_KEY and BINANCE_API_SECRET must be set.\n"
            "  Export them or add to a .env file in the project root."
        )
        sys.exit(1)
    return BinanceClient(api_key, api_secret)


# ─────────────────────────────────────────────────────────────────────────────
# Argument parser
# ─────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ── place ────────────────────────────────────────────────────────────────
    place = subparsers.add_parser("place", help="Place a new order.")
    place.add_argument(
        "--symbol", required=True,
        help="Trading pair, e.g. BTCUSDT",
    )
    place.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        help="Order direction.",
    )
    place.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        help="Order type.",
    )
    place.add_argument(
        "--qty", required=True, type=float,
        help="Order quantity (base asset).",
    )
    place.add_argument(
        "--price", type=float, default=None,
        help="Limit price (required for LIMIT orders).",
    )
    place.add_argument(
        "--stop-price", type=float, default=None,
        help="Stop price (required for STOP_MARKET orders).",
    )
    place.add_argument(
        "--tif", default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC).",
    )

    # ── account ──────────────────────────────────────────────────────────────
    subparsers.add_parser("account", help="Show testnet account balances.")

    return parser


# ─────────────────────────────────────────────────────────────────────────────
# Command handlers
# ─────────────────────────────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace) -> None:
    # Validate
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.qty)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValidationError as exc:
        _failure(str(exc))
        sys.exit(1)

    # Print request summary
    _print("\n┌─ ORDER REQUEST " + "─" * 32)
    _print(f"│  Symbol     : {symbol}")
    _print(f"│  Side       : {side}")
    _print(f"│  Type       : {order_type}")
    _print(f"│  Quantity   : {quantity}")
    if price is not None:
        _print(f"│  Price      : {price}")
    if stop_price is not None:
        _print(f"│  Stop Price : {stop_price}")
    _print("└" + "─" * 48)

    client = _get_client()

    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            response = place_limit_order(client, symbol, side, quantity, price, args.tif)
        else:  # STOP_MARKET
            response = place_stop_market_order(client, symbol, side, quantity, stop_price)
    except BinanceAPIError as exc:
        _failure(f"Binance rejected the order — code {exc.code}: {exc.msg}")
        sys.exit(1)
    except (ConnectionError, TimeoutError) as exc:
        _failure(str(exc))
        sys.exit(1)
    except Exception as exc:
        _log.exception("Unexpected error placing order")
        _failure(f"Unexpected error: {exc}")
        sys.exit(1)

    _print(format_order_response(response))
    _success(f"Order {response.get('orderId')} placed — status: {response.get('status')}")


def cmd_account(args: argparse.Namespace) -> None:  # noqa: ARG001
    client = _get_client()
    try:
        info = client.get_account()
    except (BinanceAPIError, ConnectionError, TimeoutError) as exc:
        _failure(str(exc))
        sys.exit(1)

    assets = [a for a in info.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    _print("\n┌─ ACCOUNT BALANCES " + "─" * 29)
    if not assets:
        _print("│  No non-zero balances found.")
    for a in assets:
        _print(f"│  {a['asset']:10s}  wallet: {float(a['walletBalance']):.4f}  "
               f"unrealised PnL: {float(a.get('unrealizedProfit', 0)):.4f}")
    _print("└" + "─" * 48)


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    _log.info("Command: %s  args: %s", args.command, vars(args))

    if args.command == "place":
        cmd_place(args)
    elif args.command == "account":
        cmd_account(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
