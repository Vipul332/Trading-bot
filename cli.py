#!/usr/bin/env python3
"""
Command-line entry point for the Trading Bot.

This module is intentionally "thin": it only parses arguments, calls the
validation layer, invokes the order service, and prints the outcome.
No business logic lives here -- see bot/orders.py and bot/validators.py.

Usage:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 105000
"""

from __future__ import annotations

import argparse
import sys

from bot.client import BinanceFuturesClient
from bot.config import load_settings
from bot.exceptions import (
    AuthenticationError,
    BinanceAPIError,
    ConfigurationError,
    NetworkError,
    TradingBotError,
    ValidationError,
)
from bot.formatter import (
    print_banner,
    print_error,
    print_request_summary,
    print_success,
    print_validation_error,
    sending_order_spinner,
)
from bot.logger import configure_logging, get_logger
from bot.orders import OrderService
from bot.validators import validate_order_request

logger = get_logger(__name__)


def build_arg_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Place MARKET or LIMIT orders on Binance Futures Testnet.",
    )
    parser.add_argument("--symbol", required=True, help="Trading pair symbol, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "market", "limit"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.001")
    parser.add_argument(
        "--price",
        required=False,
        default=None,
        help="Order price (required for LIMIT orders)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """
    Application entry point.

    Args:
        argv: Optional argument list (used for testing); defaults to
            ``sys.argv[1:]`` when ``None``.

    Returns:
        Process exit code: ``0`` on success, ``1`` on any handled failure.
    """
    configure_logging()
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    print_banner()

    # ---- Validation -----------------------------------------------------
    try:
        clean = validate_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        print_validation_error(str(exc))
        return 1

    print_request_summary(
        symbol=clean["symbol"],
        side=clean["side"],
        order_type=clean["order_type"],
        quantity=clean["quantity"],
        price=clean["price"],
    )

    # ---- Configuration ----------------------------------------------------
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        logger.error("Configuration error: %s", exc)
        print_error(reason=str(exc))
        return 1

    # ---- Execution --------------------------------------------------------
    client = BinanceFuturesClient(settings)
    service = OrderService(client)

    try:
        with sending_order_spinner():
            result = service.place_order(
                symbol=clean["symbol"],
                side=clean["side"],
                order_type=clean["order_type"],
                quantity=clean["quantity"],
                price=clean["price"],
            )
    except AuthenticationError as exc:
        logger.error("Authentication failed: %s", exc)
        print_error(
            reason=exc.message,
            api_error_code=exc.api_error_code,
            http_status=exc.http_status,
        )
        return 1
    except BinanceAPIError as exc:
        logger.error("Binance API error: %s", exc)
        print_error(
            reason=exc.message,
            api_error_code=exc.api_error_code,
            http_status=exc.http_status,
        )
        return 1
    except NetworkError as exc:
        logger.error("Network error: %s", exc)
        print_error(reason=str(exc))
        return 1
    except TradingBotError as exc:
        logger.exception("Unexpected trading bot error.")
        print_error(reason=str(exc))
        return 1
    except Exception:  # noqa: BLE001 - absolute last-resort safety net
        logger.exception("Unhandled exception while placing order.")
        print_error(reason="An unexpected error occurred. Check trading_bot.log for details.")
        return 1

    print_success(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
