"""Low-level Binance Futures Testnet REST client."""

from __future__ import annotations

import hashlib
import hmac
import time
import urllib.parse
from typing import Any

import requests

from bot.logging_config import setup_logging

BASE_URL = "https://testnet.binancefuture.com"
logger = setup_logging()
_log = logger.getChild("client")


class BinanceAPIError(Exception):
    # Wraps error responses returned by the Binance API.

    def __init__(self, code: int, msg: str, status_code: int | None = None):
        self.code = code
        self.msg = msg
        self.status_code = status_code
        super().__init__(f"Binance API error {code}: {msg}")


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {"X-MBX-APIKEY": self._api_key, "Content-Type": "application/x-www-form-urlencoded"}
        )
        _log.info("BinanceClient initialised (base_url=%s)", BASE_URL)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        query = urllib.parse.urlencode(params)
        sig = hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = sig
        return params

    def _request(self, method: str, path: str, signed: bool = False, **kwargs) -> Any:
        url = BASE_URL + path
        params: dict = kwargs.pop("params", {}) or {}
        data: dict = kwargs.pop("data", {}) or {}

        if signed:
            payload = {**params, **data}
            payload = self._sign(payload)
            if method.upper() in ("GET", "DELETE"):
                params = payload
            else:
                data = payload

        _log.debug("→ %s %s params=%s body=%s", method.upper(), path, params, data)

        try:
            resp = self._session.request(
                method,
                url,
                params=params if params else None,
                data=data if data else None,
                timeout=self._timeout,
                **kwargs,
            )
        except requests.exceptions.ConnectionError as exc:
            _log.error("Network error reaching %s: %s", url, exc)
            raise ConnectionError(f"Cannot reach Binance testnet ({exc})") from exc
        except requests.exceptions.Timeout:
            _log.error("Request timed out: %s %s", method, url)
            raise TimeoutError(f"Request to {url} timed out after {self._timeout}s.")

        _log.debug("← %s %s", resp.status_code, resp.text[:500])

        try:
            body = resp.json()
        except ValueError:
            _log.error("Non-JSON response: %s", resp.text[:200])
            resp.raise_for_status()
            return resp.text

        if isinstance(body, dict) and "code" in body and body["code"] != 200:
            err = BinanceAPIError(body["code"], body.get("msg", "unknown"), resp.status_code)
            _log.error("API error: %s", err)
            raise err

        if not resp.ok:
            _log.error("HTTP %s: %s", resp.status_code, body)
            resp.raise_for_status()

        return body

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_account(self) -> dict:
        """Fetch futures account info (balance, positions)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def get_exchange_info(self) -> dict:
        """Fetch exchange trading rules and symbol information."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def place_order(self, **order_params) -> dict:
        """Send a new order. Keyword args must match Binance order params."""
        _log.info("Placing order: %s", order_params)
        result = self._request("POST", "/fapi/v1/order", signed=True, data=order_params)
        _log.info("Order placed successfully: orderId=%s status=%s", result.get("orderId"), result.get("status"))
        return result

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query an existing order by orderId."""
        return self._request("GET", "/fapi/v1/order", signed=True, params={"symbol": symbol, "orderId": order_id})

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order."""
        return self._request("DELETE", "/fapi/v1/order", signed=True, data={"symbol": symbol, "orderId": order_id})
