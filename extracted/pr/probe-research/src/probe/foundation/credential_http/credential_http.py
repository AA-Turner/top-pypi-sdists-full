"""urllib for a request that carries a key (a bearer, a token header): a redirect is refused, never followed.

urllib's own redirect handler copies the request's headers, `Authorization` included, to whatever host
`Location` names (another host, plain http). httpx follows none by default; this is urllib's twin.
"""

from __future__ import annotations

import logging
import ssl
import urllib.error
import urllib.request

log = logging.getLogger(__name__)

_has_logged_refusal = False


def _log_refusal(code: int) -> None:
    """A warning the first time in this process, then debug: a caller that retries would repeat it. Debug too
    where no log is set up (a CLI, a researcher's script): Python would print the warning on their terminal.
    Never the URL: it can carry the key, and the key is the point."""
    global _has_logged_refusal
    is_first = not _has_logged_refusal and log.hasHandlers()
    _has_logged_refusal = _has_logged_refusal or is_first
    level = logging.WARNING if is_first else logging.DEBUG
    log.log(level, "a keyed request answered HTTP %d (a redirect): not followed", code)


class RefuseForeignKey(urllib.request.BaseHandler):
    """A self-hosted server's key never leaves for one of our addresses: a URLError, before any connection."""

    def _check(self, request: urllib.request.Request) -> urllib.request.Request:
        from probe.foundation.machine_slot import can_send_key

        if not can_send_key((request.get_header("Authorization") or "").removeprefix("Bearer "), request.full_url):
            raise urllib.error.URLError("this key is a self-hosted Probe server's: not sent to Probe's own server")
        return request

    http_request = https_request = _check


class RefuseRedirect(urllib.request.HTTPRedirectHandler):
    """Every 3xx goes back to the caller as its HTTPError. `Location` is never read either: a malformed
    one would raise something other than the HTTPError the caller already handles. `is_quiet`: debug
    only, and the once-per-process warning is left for a Probe key (a cloud metadata probe off a cloud
    meets captive portals all day)."""

    def __init__(self, *, is_quiet: bool = False) -> None:
        super().__init__()
        self.is_quiet = is_quiet

    def _refuse(self, _request, _response, code, _message, _headers):
        if self.is_quiet:
            log.debug("a metadata request answered HTTP %d (a redirect): not followed", code)
        else:
            _log_refusal(code)
        return None  # urllib's hook: None hands the 3xx on as an HTTPError

    http_error_301 = http_error_302 = http_error_303 = http_error_307 = http_error_308 = _refuse


def build_opener(context: ssl.SSLContext | None = None, *handlers,
                  is_quiet: bool = False) -> urllib.request.OpenerDirector:
    """urllib's opener with this TLS trust (None: urllib's default) and `handlers`, refusing every redirect
    (`is_quiet`: see RefuseRedirect). A new one per call, as `urlopen(context=...)` builds: its proxies come
    from the environment now."""
    if context is not None:
        handlers = (*handlers, urllib.request.HTTPSHandler(context=context))
    return urllib.request.build_opener(RefuseRedirect(is_quiet=is_quiet), RefuseForeignKey(), *handlers)


def open_request(request: urllib.request.Request, *, timeout: float, context: ssl.SSLContext | None = None):
    """`urllib.request.urlopen(request, timeout=, context=)`, except a 3xx raises its HTTPError."""
    return build_opener(context).open(request, timeout=timeout)


def is_gateway_refusal(code: object, body: object) -> bool:
    """Did Probe's own gateway refuse the key: a 401 with FastAPI's `{"detail": ...}` body? A proxy's 401/403 page,
    or its JSON that says nothing of ours (`invalid error response`), never is."""
    detail = body.get("detail") if isinstance(body, dict) else None
    is_ours = isinstance(detail, list) or (isinstance(detail, str) and detail != "invalid error response")
    return code == 401 and is_ours
