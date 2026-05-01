"""
Order orchestration layer.
Sits between the CLI and the raw client. Validates, builds payloads,
dispatches, and returns normalised OrderResult objects.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from bot.client import BinanceFuturesClient, BinanceAPIError
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)
from bot.logging_config import get_logger

logger = get_logger("orders")


@dataclass
class OrderResult:
    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    orig_qty: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    price: Optional[str] = None
    raw: Optional[dict] = None
    error: Optional[str] = None

    def display(self) -> str:
        if not self.success:
            return f"✗  Order FAILED — {self.error}"

        lines = [
            "─" * 52,
            f"  Order Placed Successfully",
            "─" * 52,
            f"  Order ID      : {self.order_id}",
            f"  Client OID    : {self.client_order_id}",
            f"  Symbol        : {self.symbol}",
            f"  Side          : {self.side}",
            f"  Type          : {self.order_type}",
            f"  Status        : {self.status}",
            f"  Orig Qty      : {self.orig_qty}",
            f"  Executed Qty  : {self.executed_qty}",
        ]
        if self.avg_price and float(self.avg_price) > 0:
            lines.append(f"  Avg Price     : {self.avg_price}")
        if self.price and float(self.price) > 0:
            lines.append(f"  Limit Price   : {self.price}")
        lines.append("─" * 52)
        return "\n".join(lines)


class OrderManager:
    def __init__(self, client: BinanceFuturesClient):
        self._client = client

    def place(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: str | float | None = None,
        stop_price: str | float | None = None,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        # ── Validate ──────────────────────────────────────────────────────────
        try:
            symbol = validate_symbol(symbol)
            side = validate_side(side)
            order_type = validate_order_type(order_type)
            qty = validate_quantity(quantity)
            price_d = validate_price(price, order_type)
            stop_d = validate_stop_price(stop_price, order_type)
        except ValueError as exc:
            logger.warning("Validation error: %s", exc)
            return OrderResult(success=False, error=str(exc))

        # ── Build payload ─────────────────────────────────────────────────────
        params: dict = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(qty),
        }

        if order_type in ("LIMIT", "STOP"):
            params["price"] = str(price_d)
            params["timeInForce"] = time_in_force

        if order_type in ("STOP_MARKET", "STOP"):
            params["stopPrice"] = str(stop_d)

        logger.info(
            "Placing order  symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
            symbol, side, order_type, qty, price_d, stop_d,
        )

        # ── Dispatch ──────────────────────────────────────────────────────────
        try:
            resp = self._client.place_order(**params)
        except BinanceAPIError as exc:
            logger.error("API error placing order: %s", exc)
            return OrderResult(success=False, error=str(exc))
        except (ConnectionError, TimeoutError) as exc:
            logger.error("Network error placing order: %s", exc)
            return OrderResult(success=False, error=str(exc))
        except Exception as exc:
            logger.exception("Unexpected error placing order")
            return OrderResult(success=False, error=f"Unexpected: {exc}")

        logger.info("Order response: %s", resp)

        return OrderResult(
            success=True,
            order_id=resp.get("orderId"),
            client_order_id=resp.get("clientOrderId"),
            symbol=resp.get("symbol"),
            side=resp.get("side"),
            order_type=resp.get("type"),
            status=resp.get("status"),
            orig_qty=resp.get("origQty"),
            executed_qty=resp.get("executedQty"),
            avg_price=resp.get("avgPrice"),
            price=resp.get("price"),
            raw=resp,
        )
