"""
Business logic for placing orders on Binance Futures Testnet.

This module contains the only place in the application that knows how to
turn a validated, normalized order request into a Binance API call and a
normalized :class:`OrderResult`. The CLI layer never talks to the client
directly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bot.client import BinanceFuturesClient
from bot.constants import TIME_IN_FORCE_GTC
from bot.exceptions import BinanceAPIError, NetworkError, TradingBotError, ValidationError
from bot.logger import LIMIT_ORDER_LOGGER_NAME, MARKET_ORDER_LOGGER_NAME, get_logger

logger = get_logger(__name__)
market_logger = get_logger(MARKET_ORDER_LOGGER_NAME)
limit_logger = get_logger(LIMIT_ORDER_LOGGER_NAME)


@dataclass(frozen=True)
class OrderResult:
    """Normalized representation of a successful order response."""

    order_id: Any
    status: str
    executed_qty: str
    avg_price: str
    client_order_id: str
    timestamp: Any
    raw: dict[str, Any]


class OrderService:
    """Coordinates validated order requests against the Binance API."""

    def __init__(self, client: BinanceFuturesClient) -> None:
        """
        Args:
            client: An authenticated :class:`BinanceFuturesClient` instance.
        """
        self._client = client

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None,
    ) -> OrderResult:
        """
        Dispatch to the correct order placement method based on order type.

        Args:
            symbol: Validated, uppercased trading pair (e.g. ``BTCUSDT``).
            side: Validated side, ``BUY`` or ``SELL``.
            order_type: Validated order type, ``MARKET`` or ``LIMIT``.
            quantity: Validated, positive order quantity.
            price: Validated, positive price (required for LIMIT, ignored
                for MARKET).

        Returns:
            An :class:`OrderResult` describing the placed order.

        Raises:
            ValidationError: If ``order_type`` is LIMIT but no price is given.
            BinanceAPIError: If Binance rejects the order.
            NetworkError: If the request could not be completed.
        """
        if order_type == "MARKET":
            return self.place_market_order(symbol, side, quantity)
        if order_type == "LIMIT":
            if price is None:
                raise ValidationError("Price is required for LIMIT orders.")
            return self.place_limit_order(symbol, side, quantity, price)

        raise ValidationError(f"Unsupported order type: {order_type}")

    def place_market_order(self, symbol: str, side: str, quantity: float) -> OrderResult:
        """
        Place a MARKET order.

        Args:
            symbol: Trading pair symbol.
            side: ``BUY`` or ``SELL``.
            quantity: Order quantity.

        Returns:
            An :class:`OrderResult` describing the placed order.

        Raises:
            BinanceAPIError: If Binance rejects the order.
            NetworkError: If the request could not be completed.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": quantity,
        }

        market_logger.info(
            "Placing MARKET order: symbol=%s side=%s quantity=%s", symbol, side, quantity
        )
        try:
            response = self._client.place_order(params)
        except (BinanceAPIError, NetworkError) as exc:
            market_logger.error("MARKET order failed: %s", exc)
            raise
        except Exception as exc:  # noqa: BLE001 - final safety net, re-raised as domain error
            market_logger.exception("Unexpected error while placing MARKET order.")
            raise TradingBotError(f"Unexpected error placing MARKET order: {exc}") from exc

        market_logger.info("MARKET order placed successfully: %s", response)
        return self._to_order_result(response)

    def place_limit_order(
        self, symbol: str, side: str, quantity: float, price: float
    ) -> OrderResult:
        """
        Place a LIMIT order.

        Args:
            symbol: Trading pair symbol.
            side: ``BUY`` or ``SELL``.
            quantity: Order quantity.
            price: Limit price.

        Returns:
            An :class:`OrderResult` describing the placed order.

        Raises:
            BinanceAPIError: If Binance rejects the order.
            NetworkError: If the request could not be completed.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity,
            "price": price,
            "timeInForce": TIME_IN_FORCE_GTC,
        }

        limit_logger.info(
            "Placing LIMIT order: symbol=%s side=%s quantity=%s price=%s",
            symbol,
            side,
            quantity,
            price,
        )
        try:
            response = self._client.place_order(params)
        except (BinanceAPIError, NetworkError) as exc:
            limit_logger.error("LIMIT order failed: %s", exc)
            raise
        except Exception as exc:  # noqa: BLE001 - final safety net, re-raised as domain error
            limit_logger.exception("Unexpected error while placing LIMIT order.")
            raise TradingBotError(f"Unexpected error placing LIMIT order: {exc}") from exc

        limit_logger.info("LIMIT order placed successfully: %s", response)
        return self._to_order_result(response)

    @staticmethod
    def _to_order_result(response: dict[str, Any]) -> OrderResult:
        """Convert a raw Binance order response into an :class:`OrderResult`."""
        return OrderResult(
            order_id=response.get("orderId"),
            status=response.get("status", "UNKNOWN"),
            executed_qty=response.get("executedQty", "0"),
            avg_price=response.get("avgPrice", "0"),
            client_order_id=response.get("clientOrderId", ""),
            timestamp=response.get("updateTime", response.get("transactTime", "")),
            raw=response,
        )
