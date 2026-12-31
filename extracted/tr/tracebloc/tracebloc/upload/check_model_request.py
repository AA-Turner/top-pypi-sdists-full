"""The upload's ``check-model/`` request and its re-send on a bare gateway 503.
``Model.upload_model`` sends it.
"""

from __future__ import annotations

import time
from typing import Any

from tracebloc.api.retry_after import is_busy_503
from tracebloc.client import TraceblocClient

# Timeout for the /check-model/ upload call. The server runs a
# functional test on the uploaded model, which can legitimately take
# longer than the client's default 30s — especially for large models
# or when the backend is under load. 5 minutes gives comfortable
# headroom while still catching a genuinely hung server.
_UPLOAD_MODEL_TIMEOUT_SECONDS = 300

#: The one status that says the backend never saw the request: 503 means no upstream
#: was available, so nothing was forwarded. ``check-model/`` is re-sent on it, twice,
#: after these waits. 502 and 504 are not here: a proxy can answer them after it forwarded
#: the upload (its read timeout expired while the functional test ran, or the upstream
#: died mid-request), so a re-send could store the model twice.
_GATEWAY_STATUSES = frozenset({503})
_GATEWAY_RETRY_WAITS = (2.0, 5.0)

# Indirection so tests can run the waits without sleeping.
_sleep = time.sleep


def _is_bare_gateway_error(response: Any) -> bool:
    """A 503 whose body is empty or the gateway's own HTML page.

    The gateway had no upstream to forward to, so the request never reached the
    backend and re-sending cannot persist the model twice. Any application body (JSON, or
    any text that is not an HTML page) means the backend answered: not retried. Nor is a
    503 with ``Retry-After``, which the client has already waited out.
    """
    if response.status_code not in _GATEWAY_STATUSES or is_busy_503(response):
        return False
    body = (response.content or b"").lstrip()
    return not body or body[:512].lower().startswith((b"<html", b"<!doctype html"))


def _post_check_model(  # pyright: ignore[reportUnusedFunction] - ``Model.upload_model`` sends it
    client: TraceblocClient, files: dict[str, Any], values: dict[str, Any]
) -> Any:
    """POST ``check-model/``; re-send it on a bare gateway 503, rewinding every file.
    The client re-sends it on a 503 with ``Retry-After``, which the backend answers
    before it stores the model."""
    waits = iter(_GATEWAY_RETRY_WAITS)
    while True:
        response = client.post(
            "check-model/",
            files=files,
            data=values,
            raise_on_error=False,
            timeout=_UPLOAD_MODEL_TIMEOUT_SECONDS,
            retry_on_busy_503=True,
        )
        wait = next(waits, None)
        if wait is None or not _is_bare_gateway_error(response):
            return response
        _sleep(wait)
        for handle in files.values():
            handle.seek(0)
