"""ucdpy: a Python client and analysis layer for the UCDP API."""

from .analysis import events_near, fatalities_per_100k, monthly_fatalities, top_actors, world_bank_indicator
from .client import UCDPClient
from .cache import ResponseCache
from .exceptions import (
    InvalidFilterError,
    UCDPAuthError,
    UCDPError,
    UCDPNotFoundError,
    UCDPRateLimitError,
    UCDPRequestError,
)
from .filters import FILTERS, validate_filters
from .tidy import tidy
from .citation import cite

__all__ = [
    "UCDPClient",
    "cite",
    "monthly_fatalities",
    "fatalities_per_100k",
    "top_actors",
    "events_near",
    "world_bank_indicator",
    "validate_filters",
    "tidy",
    "FILTERS",
    "UCDPError",
    "UCDPAuthError",
    "UCDPRateLimitError",
    "UCDPRequestError",
    "UCDPNotFoundError",
    "ResponseCache",
    "InvalidFilterError",
]
__version__ = "0.1.0"
