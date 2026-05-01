#!/usr/bin/env python3
"""
Trading Bot CLI — Binance Futures Testnet
=========================================
Usage:
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 90000
  python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 85000
  python cli.py account
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_stop_price
)

# ── Logger setup (must be first) ─────────────────────────────────────────────
logger = setup_logging("DEBUG")


# ── Credential helpers ────────────────────────────────────────────────────────

def _load_credentials() -> tuple[str, str]:
    """
    Resolve credentials in priority order:
      1. Environment variables  BINANCE_API_KEY / BINANCE_API_SECRET
      2. .env file in CWD
      3. Interactive prompt (stored nowhere)
    """
    key = os.environ.get("BINANCE_API_KEY", "")
    secret = os.environ.get("BINANCE_API_SECRET", "")

    if not key or not secret:
        env_file = Path(".env")
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                if line.startswith("BINANCE_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"')
                elif line.startswith("BINANCE_API_SECRET="):
                    secret = line.split("=", 1)[1].strip().strip('"')

    if not key:
        key = input("Enter Binance API Key   : ").strip()
    if not secret:
        secret = input("Enter Binance API Secret: ").strip()

    return key, secret


# ── Sub-command handlers ──────────────────────────────────────────────────────

def _handle_place(args: argparse.Namespace, manager: OrderManager) -> int:
    print()
    print("  ┌─ Order Request Summary ─────────────────────────────┐")
    print(f"  │  Symbol     : {args.symbol}")
    print(f"  │  Side       : {args.side}")
    print(f"  │  Type       : {args.type}")
    print(f"  │  Quantity   : {args.qty}")
    if args.price:
        print(f"  │  Price      : {args.price}")
    if args.stop_price:
        print(f"  │  Stop Price : {args.stop_price}")
    print("  └─────────────────────────────────────────────────────┘")
    print()

    result = manager.place(
        symbol=args.symbol,
        side=args.side,
        order_type=args.type,
        quantity=args.qty,
        price=args.price,
        stop_price=args.stop_price,
    )

    print(result.display())

    if result.success:
        logger.info(
            "SUCCESS — orderId=%s status=%s executedQty=%s",
            result.order_id, result.status, result.executed_qty,
        )
        return 0
    else:
        logger.error("FAILURE — %s", result.error)
        return 1


def _handle_account(client: BinanceFuturesClient) -> int:
    try:
        data = client.get_account()
    except (BinanceAPIError, ConnectionError, TimeoutError) as exc:
        print(f"\n✗  Could not fetch account: {exc}\n")
        return 1

    assets = [a for a in data.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    print()
    print("  ┌─ Account Balances ──────────────────────────────────┐")
    if assets:
        for a in assets:
            print(f"  │  {a['asset']:<8} wallet={float(a['walletBalance']):.4f}  unrealised PnL={float(a['unrealizedProfit']):.4f}")
    else:
        print("  │  No non-zero balances found.")
    print("  └─────────────────────────────────────────────────────┘")
    print()
    return 0


def _prompt_valid(prompt_text, validator, *args):
    """Loop until validator passes."""
    while True:
        val = input(prompt_text).strip()
        try:
            return validator(val, *args)
        except ValueError as e:
            print(f"  \033[91m✗ {e}\033[0m")

def _interactive_place(manager: OrderManager) -> None:
    print("\n  ─── Place New Order ──────────────────────────────────")
    symbol = _prompt_valid("  Symbol (e.g. BTCUSDT) : ", validate_symbol)
    side = _prompt_valid("  Side (BUY/SELL)       : ", validate_side)
    order_type = _prompt_valid("  Type (MARKET/LIMIT/STOP_MARKET/STOP): ", validate_order_type)
    qty = _prompt_valid("  Quantity              : ", validate_quantity)
    
    price = None
    if order_type in ("LIMIT", "STOP"):
        price = _prompt_valid("  Limit Price           : ", validate_price, order_type)
        
    stop_price = None
    if order_type in ("STOP_MARKET", "STOP"):
        stop_price = _prompt_valid("  Stop Price            : ", validate_stop_price, order_type)
        
    print(f"\n  Review Order:")
    print(f"  > {side} {qty} {symbol} | Type: {order_type}", end="")
    if price: print(f" | Price: {price}", end="")
    if stop_price: print(f" | Stop: {stop_price}", end="")
    print()
    
    confirm = input("\n  Execute order? (y/N): ").strip().lower()
    if confirm == 'y':
        result = manager.place(
            symbol=symbol, side=side, order_type=order_type,
            quantity=qty, price=price, stop_price=stop_price
        )
        print("\n" + result.display())
    else:
        print("  \033[93mOrder cancelled.\033[0m")

def _interactive_menu(manager: OrderManager, client: BinanceFuturesClient) -> int:
    while True:
        print("\n  ┌─ Main Menu ─────────────────────────────────────────┐")
        print("  │  [1] Place Order                                    │")
        print("  │  [2] Account Balances                               │")
        print("  │  [3] Exit                                           │")
        print("  └─────────────────────────────────────────────────────┘")
        choice = input("  Select action (1-3): ").strip()
        
        if choice == "1":
            _interactive_place(manager)
        elif choice == "2":
            _handle_account(client)
        elif choice == "3":
            print("\n  Exiting. Goodbye!\n")
            return 0
        else:
            print("  \033[91m✗ Invalid choice.\033[0m")


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet — order placement CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Market buy:
    python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001

  Limit sell:
    python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 90000

  Stop-market:
    python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.001 --stop-price 85000

  Account info:
    python cli.py account
        """,
    )

    sub = parser.add_subparsers(dest="command", required=False)

    # place
    place = sub.add_parser("place", help="Place a new futures order")
    place.add_argument("--symbol", required=True, help="Trading pair (e.g. BTCUSDT)")
    place.add_argument(
        "--side", required=True, choices=["BUY", "SELL"], type=str.upper,
        help="BUY or SELL"
    )
    place.add_argument(
        "--type", required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP"],
        type=str.upper,
        help="Order type",
    )
    place.add_argument("--qty", required=True, type=float, help="Order quantity")
    place.add_argument("--price", type=float, default=None, help="Limit price (LIMIT orders)")
    place.add_argument("--stop-price", dest="stop_price", type=float, default=None, help="Stop price (STOP_MARKET)")

    # account
    sub.add_parser("account", help="Show futures account balances")

    return parser


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    print()
    print("  ███████╗██╗   ██╗████████╗██╗   ██╗██████╗ ███████╗")
    print("  ██╔════╝██║   ██║╚══██╔══╝██║   ██║██╔══██╗██╔════╝")
    print("  █████╗  ██║   ██║   ██║   ██║   ██║██████╔╝█████╗  ")
    print("  ██╔══╝  ██║   ██║   ██║   ██║   ██║██╔══██╗██╔══╝  ")
    print("  ██║     ╚██████╔╝   ██║   ╚██████╔╝██║  ██║███████╗")
    print("  ╚═╝      ╚═════╝    ╚═╝    ╚═════╝ ╚═╝  ╚═╝╚══════╝")
    print("         Binance Futures Testnet  |  USDT-M")
    print()

    api_key, api_secret = _load_credentials()
    client = BinanceFuturesClient(api_key, api_secret)
    manager = OrderManager(client)

    if args.command == "place":
        exit_code = _handle_place(args, manager)
    elif args.command == "account":
        exit_code = _handle_account(client)
    else:
        # Launch interactive menu if no command is specified
        exit_code = _interactive_menu(manager, client)

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
