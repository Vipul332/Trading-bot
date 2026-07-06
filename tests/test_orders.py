"""Unit tests for bot.orders.OrderService."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from bot.exceptions import BinanceAPIError, NetworkError, TradingBotError, ValidationError
from bot.orders import OrderResult, OrderService


@pytest.fixture
def mock_client() -> MagicMock:
    return MagicMock()


@pytest.fixture
def service(mock_client: MagicMock) -> OrderService:
    return OrderService(mock_client)


SAMPLE_RESPONSE = {
    "orderId": 123456,
    "status": "FILLED",
    "executedQty": "0.001",
    "avgPrice": "65000.10",
    "clientOrderId": "abc123",
    "updateTime": 1735689600000,
}


class TestPlaceMarketOrder:
    def test_returns_order_result_on_success(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.return_value = SAMPLE_RESPONSE

        result = service.place_market_order("BTCUSDT", "BUY", 0.001)

        assert isinstance(result, OrderResult)
        assert result.order_id == 123456
        assert result.status == "FILLED"
        assert result.executed_qty == "0.001"
        assert result.avg_price == "65000.10"
        assert result.client_order_id == "abc123"

    def test_calls_client_with_correct_params(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.return_value = SAMPLE_RESPONSE

        service.place_market_order("BTCUSDT", "SELL", 0.5)

        mock_client.place_order.assert_called_once_with(
            {
                "symbol": "BTCUSDT",
                "side": "SELL",
                "type": "MARKET",
                "quantity": 0.5,
            }
        )

    def test_propagates_binance_api_error(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.side_effect = BinanceAPIError("Insufficient balance", api_error_code=-2019)

        with pytest.raises(BinanceAPIError):
            service.place_market_order("BTCUSDT", "BUY", 0.001)

    def test_propagates_network_error(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.side_effect = NetworkError("Connection refused")

        with pytest.raises(NetworkError):
            service.place_market_order("BTCUSDT", "BUY", 0.001)

    def test_wraps_unexpected_exception(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.side_effect = RuntimeError("boom")

        with pytest.raises(TradingBotError):
            service.place_market_order("BTCUSDT", "BUY", 0.001)


class TestPlaceLimitOrder:
    def test_returns_order_result_on_success(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.return_value = SAMPLE_RESPONSE

        result = service.place_limit_order("BTCUSDT", "SELL", 0.001, 105000.0)

        assert isinstance(result, OrderResult)
        assert result.order_id == 123456

    def test_calls_client_with_correct_params(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.return_value = SAMPLE_RESPONSE

        service.place_limit_order("BTCUSDT", "SELL", 0.001, 105000.0)

        mock_client.place_order.assert_called_once_with(
            {
                "symbol": "BTCUSDT",
                "side": "SELL",
                "type": "LIMIT",
                "quantity": 0.001,
                "price": 105000.0,
                "timeInForce": "GTC",
            }
        )


class TestPlaceOrderDispatch:
    def test_dispatches_to_market(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.return_value = SAMPLE_RESPONSE

        service.place_order("BTCUSDT", "BUY", "MARKET", 0.001, None)

        called_params = mock_client.place_order.call_args[0][0]
        assert called_params["type"] == "MARKET"

    def test_dispatches_to_limit(self, service: OrderService, mock_client: MagicMock) -> None:
        mock_client.place_order.return_value = SAMPLE_RESPONSE

        service.place_order("BTCUSDT", "BUY", "LIMIT", 0.001, 105000.0)

        called_params = mock_client.place_order.call_args[0][0]
        assert called_params["type"] == "LIMIT"

    def test_limit_without_price_raises(self, service: OrderService) -> None:
        with pytest.raises(ValidationError):
            service.place_order("BTCUSDT", "BUY", "LIMIT", 0.001, None)

    def test_unsupported_type_raises(self, service: OrderService) -> None:
        with pytest.raises(ValidationError):
            service.place_order("BTCUSDT", "BUY", "STOP", 0.001, None)
