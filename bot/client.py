"""
Low-level Binance Futures Testnet REST client.
Handles HMAC-SHA256 signing, request dispatch, and error normalisation.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import requests

from bot.logging_config import get_logger

logger = get_logger("client")

BASE_URL = "https://testnet.binancefuture.com"
_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or error payload."""

    def __init__(self, code: int, msg: str):
        self.code = code
        self.msg = msg
        super().__init__(f"[{code}] {msg}")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.
    All signed endpoints automatically attach timestamp + signature.
    """

    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceFuturesClient initialised (testnet=%s)", BASE_URL)

    # ── Private helpers ───────────────────────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        sig = hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = sig
        return params

    def _request(
        self,
        method: str,
        path: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> Any:
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{BASE_URL}{path}"
        logger.debug("→ %s %s  params=%s", method.upper(), url, {k: v for k, v in params.items() if k != "signature"})

        try:
            resp = self._session.request(
                method,
                url,
                params=params if method.upper() == "GET" else None,
                data=params if method.upper() == "POST" else None,
                timeout=_TIMEOUT,
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network failure: %s", exc)
            raise ConnectionError(f"Cannot reach Binance testnet: {exc}") from exc
        except requests.exceptions.Timeout:
            logger.error("Request timed out after %ss", _TIMEOUT)
            raise TimeoutError("Binance API request timed out.")

        logger.debug("← HTTP %s  body=%s", resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except Exception:
            resp.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        resp.raise_for_status()
        return data

    # ── Public API ────────────────────────────────────────────────────────────

    def get_exchange_info(self, symbol: str) -> dict:
        """Fetch symbol metadata (filters, precision, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo", {"symbol": symbol})

    def get_account(self) -> dict:
        """Fetch futures account balance and positions."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs) -> dict:
        """
        Place a new futures order.
        kwargs maps 1-to-1 to Binance /fapi/v1/order POST params.
        """
        return self._request("POST", "/fapi/v1/order", params=kwargs, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )
