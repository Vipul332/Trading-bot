"""
Centralized constants used across the trading bot.

Keeping these values in a single module avoids magic strings/numbers
scattered throughout the codebase and makes future changes trivial.
"""

from __future__ import annotations

# --------------------------------------------------------------------------
# Binance Futures Testnet
# --------------------------------------------------------------------------
DEFAULT_BASE_URL: str = "https://testnet.binancefuture.com"
ORDER_ENDPOINT: str = "/fapi/v1/order"
ACCOUNT_ENDPOINT: str = "/fapi/v2/account"
PING_ENDPOINT: str = "/fapi/v1/ping"
SERVER_TIME_ENDPOINT: str = "/fapi/v1/time"
EXCHANGE_INFO_ENDPOINT: str = "/fapi/v1/exchangeInfo"

# --------------------------------------------------------------------------
# Order semantics
# --------------------------------------------------------------------------
VALID_SIDES: tuple[str, ...] = ("BUY", "SELL")
VALID_ORDER_TYPES: tuple[str, ...] = ("MARKET", "LIMIT")
TIME_IN_FORCE_GTC: str = "GTC"

# --------------------------------------------------------------------------
# Networking
# --------------------------------------------------------------------------
REQUEST_TIMEOUT_SECONDS: float = 10.0
MAX_RETRIES: int = 3
RETRY_BACKOFF_SECONDS: float = 1.0
RECV_WINDOW_MS: int = 5000

# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------
LOG_DIR: str = "logs"
TRADING_BOT_LOG_FILE: str = "trading_bot.log"
MARKET_ORDER_LOG_FILE: str = "market_order.log"
LIMIT_ORDER_LOG_FILE: str = "limit_order.log"

LOG_FORMAT: str = "%(asctime)s %(levelname)-8s %(module)s %(funcName)s %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"

LOG_MAX_BYTES: int = 5 * 1024 * 1024  # 5 MB per file
LOG_BACKUP_COUNT: int = 5

# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
SYMBOL_MIN_LENGTH: int = 5  # e.g. "BTCUSDT" has 7, but allow shorter pairs
MAX_QUANTITY_DECIMALS: int = 8
MAX_PRICE_DECIMALS: int = 8
