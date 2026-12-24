"""Official Python SDK for AutoMarketAPI."""

from .client import (
    APIError,
    AuthenticationError,
    AutoMarketClient,
    AutoMarketError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "AutoMarketClient",
    "AutoMarketError",
    "AuthenticationError",
    "RateLimitError",
    "NotFoundError",
    "ValidationError",
    "APIError",
]
