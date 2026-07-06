"""
Logging configuration for the trading bot.

Three rotating log files are maintained:

* ``logs/trading_bot.log``  -- every log record from the whole application.
* ``logs/market_order.log`` -- records emitted specifically while placing
  MARKET orders.
* ``logs/limit_order.log``  -- records emitted specifically while placing
  LIMIT orders.

Call :func:`configure_logging` once at application startup, then use
:func:`get_logger` anywhere else to obtain a module-scoped logger.
"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler

from bot.constants import (
    LOG_BACKUP_COUNT,
    LOG_DATE_FORMAT,
    LOG_DIR,
    LOG_FORMAT,
    LOG_MAX_BYTES,
    LIMIT_ORDER_LOG_FILE,
    MARKET_ORDER_LOG_FILE,
    TRADING_BOT_LOG_FILE,
)

_CONFIGURED: bool = False

# Logger names used for the order-type-specific log files.
MARKET_ORDER_LOGGER_NAME = "bot.orders.market"
LIMIT_ORDER_LOGGER_NAME = "bot.orders.limit"


def _build_rotating_handler(filename: str, level: int) -> RotatingFileHandler:
    """Create a :class:`RotatingFileHandler` writing to ``logs/<filename>``."""
    path = os.path.join(LOG_DIR, filename)
    handler = RotatingFileHandler(
        path,
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
    return handler


def configure_logging(level: int = logging.INFO) -> None:
    """
    Configure application-wide logging.

    Idempotent: calling this more than once has no additional effect.

    Args:
        level: The minimum log level to record.
    """
    global _CONFIGURED
    if _CONFIGURED:
        return

    os.makedirs(LOG_DIR, exist_ok=True)

    root_logger = logging.getLogger("bot")
    root_logger.setLevel(level)
    root_logger.propagate = False
    root_logger.addHandler(_build_rotating_handler(TRADING_BOT_LOG_FILE, level))

    # Also echo warnings/errors to stderr so operators notice failures
    # without needing to tail the log file, while keeping stdout clean for
    # the Rich-formatted user-facing output.
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.ERROR)
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
    root_logger.addHandler(console_handler)

    market_logger = logging.getLogger(MARKET_ORDER_LOGGER_NAME)
    market_logger.setLevel(level)
    market_logger.addHandler(_build_rotating_handler(MARKET_ORDER_LOG_FILE, level))

    limit_logger = logging.getLogger(LIMIT_ORDER_LOGGER_NAME)
    limit_logger.setLevel(level)
    limit_logger.addHandler(_build_rotating_handler(LIMIT_ORDER_LOG_FILE, level))

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """
    Return a module-scoped logger nested under the ``bot`` namespace.

    Args:
        name: Typically ``__name__`` of the calling module.

    Returns:
        A configured :class:`logging.Logger`.
    """
    if not _CONFIGURED:
        configure_logging()
    if name.startswith("bot"):
        return logging.getLogger(name)
    return logging.getLogger(f"bot.{name}")
