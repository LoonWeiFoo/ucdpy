"""Exceptions raised by ucdp_toolkit."""


class UCDPError(Exception):
    """Base class for all ucdp_toolkit errors."""


class UCDPAuthError(UCDPError):
    """Missing, invalid or expired UCDP access token."""


class UCDPRateLimitError(UCDPError):
    """The daily request quota (5,000 requests, errors included) is used up."""


class UCDPRequestError(UCDPError):
    """Any other failed request (bad parameters, server error, network error)."""
