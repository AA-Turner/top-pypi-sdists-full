"""The session :class:`~tracebloc.client.TraceblocClient` sends every request on.

It keeps the user's credentials with the host they were meant for:

- ``~/.netrc`` is not read, on the first request or on a redirect. requests would
  otherwise replace our ``Authorization`` with an entry for the API's host, or send
  an entry to a download host. The proxy and CA variables still apply, which
  ``trust_env = False`` would drop too.
- A write is never redirected: a 307 would send its body, a password or a model,
  to whatever host the answer names.
- A read that is redirected to another host leaves the tracebloc headers behind.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urljoin, urlsplit

from requests.models import PreparedRequest, Response

from tracebloc.api.multipart import StreamingMultipartSession
from tracebloc.exceptions import APIError

#: Methods whose redirects are followed: they carry no body.
_READS = frozenset({"GET", "HEAD", "OPTIONS"})

#: Headers that identify the user to the tracebloc API, and to no other host.
_TRACEBLOC_HEADERS = ("Authorization", "X-Tracebloc-Account")


def _headers_as_given(request: PreparedRequest) -> PreparedRequest:
    """An auth that adds nothing. With one set, requests does not look in ``.netrc``."""
    return request


def _host(url: str) -> str | None:
    try:
        return urlsplit(url).hostname
    except ValueError:
        return None


def _redirect_error(request: PreparedRequest, response: Response) -> APIError:
    """What a redirected write raises. Hosts only: a URL's query can hold a secret."""
    sent_to = request.url or ""
    location = response.headers.get("Location")
    try:
        target = _host(urljoin(sent_to, location)) if location else None
    except ValueError:
        target = None
    return APIError(
        response.status_code,
        f"{_host(sent_to)} answered this {request.method} request with a redirect to "
        f"{target or 'an unnamed address'} (HTTP {response.status_code}). It was not "
        "followed, because that would send your data there. Check for a proxy between "
        "you and tracebloc, or contact tracebloc support.",
    )


class ApiSession(StreamingMultipartSession):
    """A session that sends credentials only where the caller put them."""

    def __init__(self) -> None:
        super().__init__()
        self.auth = _headers_as_given

    def send(self, request: PreparedRequest, **kwargs: Any) -> Response:
        """Send ``request``; a redirected write raises :class:`APIError`."""
        response = super().send(request, **kwargs)
        if request.method not in _READS and 300 <= response.status_code < 400:
            response.close()
            raise _redirect_error(request, response)
        return response

    def get_redirect_target(self, resp: Response) -> str | None:
        """Where a read goes next; a write goes nowhere."""
        # Not allow_redirects=False: requests still parses the Location then, and
        # a malformed one raises a bare ValueError.
        return super().get_redirect_target(resp) if resp.request.method in _READS else None

    def rebuild_auth(self, prepared_request: PreparedRequest, response: Response) -> None:
        """Drop the tracebloc headers on a redirect to another host, and add none."""
        if self.should_strip_auth(response.request.url or "", prepared_request.url or ""):
            for name in _TRACEBLOC_HEADERS:
                prepared_request.headers.pop(name, None)
