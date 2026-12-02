"""Programs: check a program name, and resolve it to its program.

A program name resolves to the id the platform gives it (``p_`` and twelve base62
characters) with :func:`send_resolve`, which makes the program the first time an
organization uses the name.
"""

from __future__ import annotations

import re
import urllib.parse
from typing import Any

from . import _http, identity

# A program name is an ASCII letter or digit, then letters, digits, ".", "_" or "-",
# at most 64 characters. Serve compares names without case and keeps the case typed.
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
# Reserved in any case, so that a name never looks like a program id.
_RESERVED_PREFIX = "p_"

# A serve without program names answers the by-name route with one of these: self-host
# release 2026-001 answers PUT with 405 and reads a GET's name as a program id.
NO_PROGRAM_NAMES_STATUSES = (404, 405)


def send_resolve(client: _http.ApiClient, name: str) -> dict[str, Any] | None:
    """Get or create the program named ``name``, and return serve's answer.

    The answer is ``{"program_id", "name", "created"}``. ``created`` is true when this
    request made the program. Returns None when the server has no program names, and
    raises :class:`cmpnd.ApiError` for any other refusal, such as the plan's program limit.

    The request is idempotent: serve gives one name one program, so a retried request
    that lost its answer finds the program the first request made.
    """
    validate_program_name(name)
    try:
        return client.put("/api/v1/programs/by-name/" + urllib.parse.quote(name, safe=""))
    except _http.ApiError as exc:
        if exc.status_code in NO_PROGRAM_NAMES_STATUSES:
            return None
        raise


def program_id_for(client: _http.ApiClient, ref: str) -> str:
    """Return the program id ``ref`` names: a ``p_`` id as given, or a program name looked up.

    The lookup never makes a program, and nothing here takes a program signature hash: a
    string that is not a ``p_`` id is a name. Raises :class:`cmpnd.ApiError` (404) when no
    program of the organization answers to the name, and (410) when a purged program held it.
    """
    if identity.is_program_id(ref.strip()):
        return ref.strip()
    validate_program_name(ref)
    try:
        answer = client.get("/api/v1/programs/by-name/" + urllib.parse.quote(ref, safe=""))
    except _http.ApiError as exc:
        if exc.status_code == 404:
            raise _http.ApiError(f"no program in your organization is named {ref!r}", status_code=404) from exc
        if exc.status_code == 410:
            raise _http.ApiError(f"{ref!r} belongs to a purged program", status_code=410) from exc
        raise
    return answer["program_id"]


def validate_program_name(name: object) -> str:
    """Return ``name`` when it is a valid program name, and raise ``ValueError`` otherwise.

    Serve checks the same syntax. Checking it here makes a bad name fail where it is
    declared, with no network call, instead of in the exporter after the program runs.
    """
    if not isinstance(name, str) or not _NAME.fullmatch(name) or name.lower().startswith(_RESERVED_PREFIX):
        raise ValueError(
            f"{name!r} is not a valid program name. A program name is a letter or digit followed by "
            "letters, digits, '.', '_' or '-', at most 64 characters, and does not start with p_."
        )
    return name
