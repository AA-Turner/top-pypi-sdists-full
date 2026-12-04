"""Shared HTTP-response utilities.

Used by both :mod:`tracebloc.client` (the new HTTP client) and
:mod:`tracebloc.user` (legacy inline callers, pending SDK.1
migration). Keep this module dependency-light — no imports of the
rest of the package — so it stays usable from either side of the
refactor.
"""

from __future__ import annotations

import json as _json
import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, TypeGuard, cast

if TYPE_CHECKING:
    import requests

#: A machine code as the platform names a refusal (``not_hideable``,
#: ``LOAD_FAILED``): one identifier in one case, never a sentence.
_CODE_SHAPE = re.compile(r"[a-z][a-z0-9_]*|[A-Z][A-Z0-9_]*")


def _is_code(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and _CODE_SHAPE.fullmatch(value) is not None


def error_code(body: Mapping[str, object]) -> str | None:
    """An error body's machine code: ``code``, else an ``error`` that is a code.

    Never ``message``: that key is always text.
    """
    code = body.get("code")
    if isinstance(code, str) and code:
        return code
    error = body.get("error")
    return error if _is_code(error) else None


def error_text(body: Mapping[str, object]) -> str | None:
    """An error body's text for a person: ``message``, else ``detail``, else an
    ``error`` that is a sentence (a coded ``error`` is never shown), else None.

    Reads the platform's error body with or without its ``message`` key.
    """
    for key in ("message", "detail", "error"):
        value = body.get(key)
        if isinstance(value, str) and value:
            if key == "error" and (_is_code(value) or value == body.get("code")):
                return None
            return value
    return None


def own_message(body: Mapping[str, object]) -> bool:
    """True when ``message`` is the view's own words, not the platform's copy
    of a DRF ``detail`` or a prose ``error``, so both body shapes read alike."""
    message = body.get("message")
    return (
        isinstance(message, str)
        and bool(message)
        and message not in (body.get("detail"), body.get("error"))
    )


#: Said after a 401 on an authenticated call: the token was revoked (a sign-out
#: elsewhere) or expired, and the backend's own "Token has been revoked." names
#: no next step.
SESSION_ENDED_HINT = (
    "Your session has expired or was signed out. "
    "Sign in again with User(...) (or user.login())."
)


def with_session_hint(message: str, status_code: object) -> str:
    """``message``, plus :data:`SESSION_ENDED_HINT` when ``status_code`` is 401."""
    if status_code == 401:
        return f"{message}\n{SESSION_ENDED_HINT}" if message else SESSION_ENDED_HINT
    return message


def extract_error_message(response: requests.Response) -> str:
    """Best-effort user-facing error string from an HTTP response.

    :func:`error_text` of the JSON body, else ``response.reason``, else a
    generic string; a 401 adds :data:`SESSION_ENDED_HINT`. Never raises.
    """
    return with_session_hint(_response_text(response), response.status_code)


def _response_text(response: requests.Response) -> str:
    try:
        body = response.json()
    except (ValueError, _json.JSONDecodeError):
        body = None
    if isinstance(body, dict):
        text = error_text(cast("dict[str, object]", body))
        if text:
            return text
    return getattr(response, "reason", "") or "Unknown error"


# TODO(tracebloc/backend#9179): training and upload still import the
# private name; it goes once they import the public one.
_extract_error_message = extract_error_message


# The backend's one fixed answer for a model the link (``check-model/``) or
# experiment create (``experiments/``) cannot load: missing, not the caller's,
# or one that did not build MyModel() — ``LOAD_FAILED`` in the backend's
# ``experiments/services/check_model_link.py``. Since the September 2026
# backend update both calls also require the ``ModelUpload`` row an upload
# writes, and a model uploaded before that update has none; there is no
# backfill, so the way out is to upload it again. Matched on the text's
# prefix, which every platform version sends (not every one sends a code). The
# colon is load-bearing: ``link_model_service.py`` also sends
# ``f"Model File Load Failed {e}"`` (no colon) when the user's own MyModel()
# raises, and a re-upload does not fix that, so it must not get the hint.
LOAD_FAILED_PREFIX = "Model File Load Failed:"
REUPLOAD_HINT = (
    "If you uploaded this model before the September 2026 tracebloc platform "
    "update, run `user.upload_model(...)` again, then link it."
)


def is_load_failed(message: object) -> bool:
    """True when ``message`` is the backend's ``LOAD_FAILED`` text."""
    return isinstance(message, str) and message.startswith(LOAD_FAILED_PREFIX)
