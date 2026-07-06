"""
A thin, authenticated wrapper around the Binance Futures Testnet REST API.

This module deliberately avoids the ``python-binance`` package so that the
signing, retry, and error-handling behaviour is fully transparent and easy
to reason about/test. Only ``requests`` is used for HTTP transport.
"""

from __future__ import annotations

import time
from typing import Any

import requests

from bot.config import Settings
from bot.constants import (
    MAX_RETRIES,
    ORDER_ENDPOINT,
    RECV_WINDOW_MS,
    REQUEST_TIMEOUT_SECONDS,
    RETRY_BACKOFF_SECONDS,
)
from bot.exceptions import AuthenticationError, BinanceAPIError, NetworkError
from bot.logger import get_logger
from bot.utils import current_timestamp_ms, sign_payload

logger = get_logger(__name__)


class BinanceFuturesClient:
    """
    Authenticated HTTP client for the Binance Futures Testnet API.

    Handles request signing, retries with backoff, timeouts, and mapping
    of transport/API failures onto the application's exception hierarchy.
    """

    def __init__(self, settings: Settings, session: requests.Session | None = None) -> None:
        """
        Args:
            settings: Resolved application settings (API key/secret/base URL).
            session: Optional pre-built :class:`requests.Session`, primarily
                useful for dependency injection in tests.
        """
        self._settings = settings
        self._session = session or requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": settings.api_key})

    def _signed_request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Perform a signed request against the Binance Futures API.

        Args:
            method: HTTP method, e.g. ``"POST"``.
            endpoint: API path, e.g. ``/fapi/v1/order``.
            params: Request parameters (unsigned).

        Returns:
            The parsed JSON response body.

        Raises:
            NetworkError: On connection errors or timeouts.
            AuthenticationError: When Binance rejects the credentials.
            BinanceAPIError: For any other non-2xx or error-coded response.
        """
        url = f"{self._settings.base_url}{endpoint}"

        request_params = dict(params)
        request_params["timestamp"] = current_timestamp_ms()
        request_params["recvWindow"] = RECV_WINDOW_MS
        request_params["signature"] = sign_payload(self._settings.api_secret, request_params)

        last_exception: Exception | None = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                logger.info(
                    "API Request -> method=%s url=%s attempt=%d params=%s",
                    method,
                    url,
                    attempt,
                    {k: v for k, v in params.items()},
                )
                response = self._session.request(
                    method=method,
                    url=url,
                    params=request_params,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
                return self._handle_response(response)

            except requests.exceptions.Timeout as exc:
                last_exception = exc
                logger.warning("Request timed out on attempt %d/%d: %s", attempt, MAX_RETRIES, exc)

            except requests.exceptions.ConnectionError as exc:
                last_exception = exc
                logger.warning(
                    "Connection error on attempt %d/%d: %s", attempt, MAX_RETRIES, exc
                )

            except (AuthenticationError, BinanceAPIError):
                # Do not retry application-level/auth errors -- retrying
                # won't fix a bad API key or a rejected order.
                raise

            if attempt < MAX_RETRIES:
                time.sleep(RETRY_BACKOFF_SECONDS * attempt)

        logger.error("Request failed after %d attempts: %s", MAX_RETRIES, last_exception)
        raise NetworkError(
            f"Could not reach Binance Futures Testnet after {MAX_RETRIES} attempts: "
            f"{last_exception}"
        )

    @staticmethod
    def _handle_response(response: requests.Response) -> dict[str, Any]:
        """
        Parse and validate a Binance HTTP response.

        Args:
            response: The raw HTTP response object.

        Returns:
            The parsed JSON body on success.

        Raises:
            AuthenticationError: For 401/403 responses.
            BinanceAPIError: For any other non-2xx response or an
                application-level error payload.
        """
        try:
            body = response.json()
        except ValueError:
            body = {}

        logger.info(
            "API Response <- status=%d body=%s", response.status_code, body
        )

        if response.status_code in (401, 403):
            raise AuthenticationError(
                message=body.get("msg", "Authentication failed. Check your API key/secret."),
                api_error_code=body.get("code"),
                http_status=response.status_code,
            )

        if not response.ok:
            raise BinanceAPIError(
                message=body.get("msg", f"Binance API returned HTTP {response.status_code}."),
                api_error_code=body.get("code"),
                http_status=response.status_code,
            )

        if isinstance(body, dict) and "code" in body and int(body["code"]) < 0:
            raise BinanceAPIError(
                message=body.get("msg", "Binance API returned an error."),
                api_error_code=body.get("code"),
                http_status=response.status_code,
            )

        return body

    def place_order(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Submit a new order to Binance Futures Testnet.

        Args:
            params: Order parameters as expected by ``POST /fapi/v1/order``
                (symbol, side, type, quantity, price, timeInForce, etc.).

        Returns:
            The parsed order response from Binance.
        """
        return self._signed_request("POST", ORDER_ENDPOINT, params)
