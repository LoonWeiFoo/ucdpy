"""ucdp_toolkit: a Python client and analysis layer for the UCDP API."""

from .analysis import events_near, fatalities_per_100k, monthly_fatalities, top_actors, world_bank_indicator
from .client import UCDPClient
from .exceptions import UCDPAuthError, UCDPError, UCDPRateLimitError, UCDPRequestError

__all__ = [
    "UCDPClient",
    "monthly_fatalities",
    "fatalities_per_100k",
    "top_actors",
    "events_near",
    "world_bank_indicator",
    "UCDPError",
    "UCDPAuthError",
    "UCDPRateLimitError",
    "UCDPRequestError",
]
__version__ = "0.1.0"
