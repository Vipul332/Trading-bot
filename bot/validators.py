"""
Input validation for order parameters.

Every function here either returns a cleaned/normalized value or raises
:class:`bot.exceptions.ValidationError` with a friendly, user-facing
message. No network calls happen in this module -- it is pure, fast, and
fully unit-testable.
"""

from __future__ import annotations

from bot.constants import VALID_ORDER_TYPES, VALID_SIDES
from bot.exceptions import ValidationError


def validate_symbol(symbol: str) -> str:
    """
    Validate a trading pair symbol (e.g. ``BTCUSDT``).

    Rules:
        * Must not be empty.
        * Must be uppercase.
        * Must contain only alphanumeric characters.

    Args:
        symbol: The raw symbol string supplied by the user.

    Returns:
        The validated, uppercased symbol.

    Raises:
        ValidationError: If the symbol is empty, not alphanumeric, or
            contains lowercase letters.
    """
    if symbol is None or not symbol.strip():
        raise ValidationError("Symbol cannot be empty.")

    candidate = symbol.strip()

    if not candidate.isalnum():
        raise ValidationError(
            f"Symbol '{candidate}' is invalid. Only letters and numbers are allowed."
        )

    if candidate != candidate.upper():
        raise ValidationError(
            f"Symbol '{candidate}' must be uppercase (e.g. 'BTCUSDT')."
        )

    return candidate.upper()


def validate_side(side: str) -> str:
    """
    Validate an order side.

    Args:
        side: The raw side string supplied by the user.

    Returns:
        The validated, uppercased side (``BUY`` or ``SELL``).

    Raises:
        ValidationError: If the side is not one of the allowed values.
    """
    if side is None or not side.strip():
        raise ValidationError("Side cannot be empty.")

    candidate = side.strip().upper()
    if candidate not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(VALID_SIDES)}."
        )
    return candidate


def validate_order_type(order_type: str) -> str:
    """
    Validate an order type.

    Args:
        order_type: The raw order type string supplied by the user.

    Returns:
        The validated, uppercased order type (``MARKET`` or ``LIMIT``).

    Raises:
        ValidationError: If the order type is not one of the allowed values.
    """
    if order_type is None or not order_type.strip():
        raise ValidationError("Order type cannot be empty.")

    candidate = order_type.strip().upper()
    if candidate not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(VALID_ORDER_TYPES)}."
        )
    return candidate


def validate_quantity(quantity: float | str) -> float:
    """
    Validate an order quantity.

    Args:
        quantity: The raw quantity supplied by the user (str or float).

    Returns:
        The validated quantity as a positive float.

    Raises:
        ValidationError: If the quantity is not a valid float or is <= 0.
    """
    try:
        value = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(
            f"Quantity '{quantity}' is invalid. It must be a number."
        ) from None

    if value <= 0:
        raise ValidationError("Quantity must be greater than zero.")

    return value


def validate_price(price: float | str | None, order_type: str) -> float | None:
    """
    Validate an order price, which is only required for LIMIT orders.

    Args:
        price: The raw price supplied by the user, or ``None``.
        order_type: The already-validated order type (``MARKET``/``LIMIT``).

    Returns:
        The validated price as a positive float, or ``None`` for MARKET
        orders where no price was supplied.

    Raises:
        ValidationError: If a LIMIT order is missing a price, or if a
            supplied price is not a valid positive number.
    """
    if order_type == "LIMIT":
        if price is None or (isinstance(price, str) and not price.strip()):
            raise ValidationError("Price is required for LIMIT orders.")
        try:
            value = float(price)
        except (TypeError, ValueError):
            raise ValidationError(
                f"Price '{price}' is invalid. It must be a number."
            ) from None
        if value <= 0:
            raise ValidationError("Price must be greater than zero.")
        return value

    # MARKET orders ignore price entirely, but validate it if supplied
    # so users get quick feedback about an obviously wrong value.
    if price is not None and str(price).strip():
        try:
            value = float(price)
        except (TypeError, ValueError):
            raise ValidationError(
                f"Price '{price}' is invalid. It must be a number."
            ) from None
        if value <= 0:
            raise ValidationError("Price must be greater than zero.")
        return None  # MARKET orders never send a price to the API

    return None


def validate_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None,
) -> dict[str, object]:
    """
    Run all field validators and return a fully normalized order request.

    Args:
        symbol: Raw trading pair symbol.
        side: Raw order side.
        order_type: Raw order type.
        quantity: Raw order quantity.
        price: Raw order price (optional, required for LIMIT).

    Returns:
        A dictionary with normalized keys: ``symbol``, ``side``,
        ``order_type``, ``quantity``, ``price``.

    Raises:
        ValidationError: If any individual field fails validation.
    """
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_quantity = validate_quantity(quantity)
    clean_price = validate_price(price, clean_type)

    return {
        "symbol": clean_symbol,
        "side": clean_side,
        "order_type": clean_type,
        "quantity": clean_quantity,
        "price": clean_price,
    }
