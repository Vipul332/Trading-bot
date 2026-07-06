"""
Custom exception hierarchy for the trading bot.

Using dedicated exception types (instead of bare ``Exception``) lets the
CLI layer decide exactly how to present a failure to the user, without
ever leaking a raw stack trace.
"""

from __future__ import annotations


class TradingBotError(Exception):
    """Base class for every exception raised by this application."""


class ConfigurationError(TradingBotError):
    """Raised when required configuration (e.g. API keys) is missing/invalid."""


class ValidationError(TradingBotError):
    """Raised when user-supplied order parameters fail validation."""


class NetworkError(TradingBotError):
    """Raised for connection failures, DNS errors, or request timeouts."""


class TimeoutError(NetworkError):  # noqa: A001 - intentional shadow, domain specific
    """Raised specifically when a request exceeds the configured timeout."""


class BinanceAPIError(TradingBotError):
    """
    Raised when Binance responds with a non-2xx status code or an
    application-level error payload (e.g. ``{"code": -1121, "msg": "..."}``).
    """

    def __init__(
        self,
        message: str,
        api_error_code: int | None = None,
        http_status: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.api_error_code = api_error_code
        self.http_status = http_status


class AuthenticationError(BinanceAPIError):
    """Raised when Binance rejects the request due to bad/missing credentials."""
