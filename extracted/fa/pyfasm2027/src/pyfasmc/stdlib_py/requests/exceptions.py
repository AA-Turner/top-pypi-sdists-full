"""Pure-FASM compiled `requests.exceptions` markers."""

from __future__ import annotations


class RequestException:
    """Compatibility exception marker for `requests.exceptions.RequestException`."""


class ConnectionError(RequestException):
    """Compatibility exception marker for network connection errors."""


class Timeout(RequestException):
    """Compatibility exception marker for HTTP timeout errors."""


class HTTPError(RequestException):
    """Compatibility exception marker for non-2xx HTTP responses."""
