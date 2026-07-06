"""
Application configuration.

Responsible for loading environment variables (from a ``.env`` file or the
real process environment) and exposing them as a single, validated,
immutable :class:`Settings` object. No other module should call
``os.environ`` directly -- everything flows through here.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from bot.constants import DEFAULT_BASE_URL
from bot.exceptions import ConfigurationError


@dataclass(frozen=True)
class Settings:
    """Immutable application settings resolved at startup."""

    api_key: str
    api_secret: str
    base_url: str

    def masked_api_key(self) -> str:
        """Return the API key with all but the last 4 characters hidden."""
        if len(self.api_key) <= 4:
            return "****"
        return f"{'*' * (len(self.api_key) - 4)}{self.api_key[-4:]}"


def load_settings(env_file: str = ".env") -> Settings:
    """
    Load and validate application settings.

    Args:
        env_file: Path to the ``.env`` file to load (relative to CWD).

    Returns:
        A populated :class:`Settings` instance.

    Raises:
        ConfigurationError: If required environment variables are missing
            or empty.
    """
    load_dotenv(dotenv_path=env_file, override=False)

    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    base_url = os.getenv("BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL

    missing = [
        name
        for name, value in (
            ("BINANCE_API_KEY", api_key),
            ("BINANCE_API_SECRET", api_secret),
        )
        if not value
    ]
    if missing:
        raise ConfigurationError(
            "Missing required environment variable(s): "
            f"{', '.join(missing)}. Copy .env.example to .env and fill in "
            "your Binance Futures Testnet API credentials."
        )

    if not base_url.startswith("https://"):
        raise ConfigurationError(
            f"BASE_URL must use https:// (got: '{base_url}')."
        )

    return Settings(api_key=api_key, api_secret=api_secret, base_url=base_url)
