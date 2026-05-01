"""
Input validation for order parameters.
Raises ValueError with descriptive messages on bad input.
"""

from __future__ import annotations
from decimal import Decimal, InvalidOperation


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not symbol or not symbol.isalnum():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Must be alphanumeric (e.g. BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Choose from: {', '.join(VALID_SIDES)}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    ot = order_type.strip().upper()
    if ot not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{ot}'. Choose from: {', '.join(VALID_ORDER_TYPES)}."
        )
    return ot


def validate_quantity(qty: str | float) -> Decimal:
    try:
        value = Decimal(str(qty))
    except InvalidOperation:
        raise ValueError(f"Invalid quantity '{qty}'. Must be a positive number.")
    if value <= 0:
        raise ValueError(f"Quantity must be > 0. Got {value}.")
    return value


def validate_price(price: str | float | None, order_type: str) -> Decimal | None:
    if order_type in ("MARKET", "STOP_MARKET"):
        return None
    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")
    try:
        value = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")
    if value <= 0:
        raise ValueError(f"Price must be > 0. Got {value}.")
    return value


def validate_stop_price(stop_price: str | float | None, order_type: str) -> Decimal | None:
    if order_type not in ("STOP_MARKET", "STOP"):
        return None
    if stop_price is None:
        raise ValueError(f"stopPrice is required for {order_type} orders.")
    try:
        value = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Invalid stopPrice '{stop_price}'.")
    if value <= 0:
        raise ValueError(f"stopPrice must be > 0. Got {value}.")
    return value
