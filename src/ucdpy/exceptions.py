"""Exceptions raised by ucdpy."""


class UCDPError(Exception):
    """Base class for all ucdpy errors."""


class UCDPAuthError(UCDPError):
    """Missing, invalid or expired UCDP access token."""


class UCDPRateLimitError(UCDPError):
    """The daily request quota (5,000 requests, errors included) is used up."""


class UCDPRequestError(UCDPError):
    """Any other failed request (bad parameters, server error, network error).

    ``status_code`` holds the HTTP status, or ``None`` when no response came back
    (timeouts, connection errors).
    """

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class UCDPNotFoundError(UCDPRequestError):
    """HTTP 404: usually a misspelt resource name or a version UCDP doesn't have."""


class InvalidFilterError(UCDPError, ValueError):
    """A filter name or value is not valid for the resource.

    Raised before any request is sent, so a typo costs no quota. Also a
    ``ValueError``, because the problem is a bad argument value.
    """
