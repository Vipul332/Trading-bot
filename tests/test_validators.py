"""Unit tests for bot.validators."""

from __future__ import annotations

import pytest

from bot.exceptions import ValidationError
from bot.validators import (
    validate_order_request,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_symbol,
)


class TestValidateSymbol:
    def test_valid_symbol_passes(self) -> None:
        assert validate_symbol("BTCUSDT") == "BTCUSDT"

    def test_empty_symbol_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_symbol("")

    def test_none_symbol_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_symbol(None)  # type: ignore[arg-type]

    def test_lowercase_symbol_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_symbol("btcusdt")

    def test_non_alphanumeric_symbol_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_symbol("BTC-USDT")

    def test_symbol_with_whitespace_is_trimmed(self) -> None:
        assert validate_symbol("  BTCUSDT  ") == "BTCUSDT"


class TestValidateSide:
    @pytest.mark.parametrize("value", ["BUY", "buy", "Buy", "SELL", "sell"])
    def test_valid_sides_pass(self, value: str) -> None:
        assert validate_side(value) == value.upper()

    def test_invalid_side_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_side("HOLD")

    def test_empty_side_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_side("")


class TestValidateOrderType:
    @pytest.mark.parametrize("value", ["MARKET", "market", "LIMIT", "limit"])
    def test_valid_types_pass(self, value: str) -> None:
        assert validate_order_type(value) == value.upper()

    def test_invalid_type_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_order_type("STOP")

    def test_empty_type_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_order_type("")


class TestValidateQuantity:
    def test_valid_quantity_passes(self) -> None:
        assert validate_quantity("0.001") == 0.001

    def test_valid_float_quantity_passes(self) -> None:
        assert validate_quantity(1.5) == 1.5

    def test_zero_quantity_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_quantity(0)

    def test_negative_quantity_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_quantity(-1)

    def test_non_numeric_quantity_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_quantity("abc")


class TestValidatePrice:
    def test_market_order_without_price_returns_none(self) -> None:
        assert validate_price(None, "MARKET") is None

    def test_limit_order_without_price_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_price(None, "LIMIT")

    def test_limit_order_with_valid_price_passes(self) -> None:
        assert validate_price("105000", "LIMIT") == 105000.0

    def test_limit_order_with_negative_price_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_price("-5", "LIMIT")

    def test_limit_order_with_non_numeric_price_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_price("abc", "LIMIT")


class TestValidateOrderRequest:
    def test_full_market_order_request(self) -> None:
        result = validate_order_request("BTCUSDT", "buy", "market", "0.001", None)
        assert result == {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "order_type": "MARKET",
            "quantity": 0.001,
            "price": None,
        }

    def test_lowercase_symbol_raises_in_full_request(self) -> None:
        with pytest.raises(ValidationError):
            validate_order_request("btcusdt", "buy", "market", "0.001", None)

    def test_full_limit_order_request(self) -> None:
        result = validate_order_request("BTCUSDT", "sell", "limit", "0.001", "105000")
        assert result == {
            "symbol": "BTCUSDT",
            "side": "SELL",
            "order_type": "LIMIT",
            "quantity": 0.001,
            "price": 105000.0,
        }

    def test_limit_order_missing_price_raises(self) -> None:
        with pytest.raises(ValidationError):
            validate_order_request("BTCUSDT", "BUY", "LIMIT", "0.001", None)
