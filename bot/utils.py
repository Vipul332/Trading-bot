"""
Small, dependency-free helper functions shared across the codebase.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from urllib.parse import urlencode


def current_timestamp_ms() -> int:
    """Return the current Unix timestamp in milliseconds, as required by Binance."""
    return int(time.time() * 1000)


def sign_payload(secret: str, params: dict[str, object]) -> str:
    """
    Compute the HMAC-SHA256 signature Binance requires for signed endpoints.

    Args:
        secret: The account's API secret.
        params: The request parameters (excluding the signature itself).

    Returns:
        The hex-encoded HMAC-SHA256 signature.
    """
    query_string = urlencode(params)
    return hmac.new(
        secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()


def build_query_string(params: dict[str, object]) -> str:
    """URL-encode a dictionary of request parameters, preserving order."""
    return urlencode(params)


def mask_secret(value: str, visible: int = 4) -> str:
    """Mask all but the last ``visible`` characters of a sensitive string."""
    if len(value) <= visible:
        return "*" * len(value)
    return f"{'*' * (len(value) - visible)}{value[-visible:]}"


def format_float(value: float | None) -> str:
    """Format a float for display, or return 'N/A' if it is None."""
    if value is None:
        return "N/A"
    return f"{value:g}"
