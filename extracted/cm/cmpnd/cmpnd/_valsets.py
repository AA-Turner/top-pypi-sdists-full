"""Validation-set HTTP calls behind ``cmpnd.Client``'s valset methods.

Private helpers: the public surface is ``create_valset`` / ``list_valsets`` /
``get_valset`` / ``list_valset_entries`` / ``create_valset_entry`` /
``delete_valset_entry`` on :class:`cmpnd.Client`, which delegate here with the
client's credentials. Each function reaches one backend route over the shared
``_http`` transport. An entry's input comes from exactly one source — an
assessment's trace (``from_assessment``) or a JSON ``inputs`` object; the
expected output is always the caller's.
"""

from __future__ import annotations

import datetime
from typing import Any

from cmpnd_ingest.endpoints import Endpoints

from . import _account, _http, configuration, programs


def default_name() -> str:
    """The valset name assigned when the caller omits one — a human-readable
    date label. Names are not required to be unique (the id identifies a
    valset), so a repeated name is fine and needs no collision suffix."""
    return f"valset-{datetime.datetime.now():%Y%m%d-%H%M%S}"


def create(
    program: str, *, name: str | None = None, api_key: str | None = None, endpoint: str | Endpoints | None = None
) -> dict[str, Any]:
    """Create a valset owned by ``program``, a program name or ``p_`` id. ``name`` is auto-assigned when omitted."""
    client = _client(api_key, endpoint)
    payload = {"program": programs.program_id_for(client, program), "name": name or default_name()}
    return client.post("/api/v1/valsets", json=payload)


def list(
    program: str,
    *,
    limit: int = 50,
    offset: int = 0,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> dict[str, Any]:
    """List the valsets of ``program``, a program name or ``p_`` id, newest first.

    Returns ``{"valsets": [...], "total": N, "limit", "offset", "has_more"}``.
    ``limit`` / ``offset`` page the full set — the server clamps ``limit`` to at
    most 200.
    """
    client = _client(api_key, endpoint)
    params = {"program": programs.program_id_for(client, program), "limit": str(limit), "offset": str(offset)}
    return client.get("/api/v1/valsets", params=params)


def get(valset_id: str, *, api_key: str | None = None, endpoint: str | Endpoints | None = None) -> dict[str, Any]:
    """Fetch one valset with its field shape and current version."""
    return _client(api_key, endpoint).get(f"/api/v1/valsets/{valset_id}")


def list_entries(
    valset_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> dict[str, Any]:
    """List a valset's active entries.

    Returns ``{"entries": [...], "total": N, "limit", "offset", "has_more"}``.
    ``limit`` / ``offset`` page the full set — the server clamps ``limit`` to at
    most 200.
    """
    params = {"limit": str(limit), "offset": str(offset)}
    return _client(api_key, endpoint).get(f"/api/v1/valsets/{valset_id}/entries", params=params)


def create_entry(
    valset_id: str,
    *,
    expected_outputs: dict[str, Any],
    inputs: dict[str, Any] | None = None,
    from_assessment: str | None = None,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> dict[str, Any]:
    """Add one entry to a valset.

    The input comes from exactly one source: pass ``from_assessment`` and the
    server derives the inputs from that assessment's trace, or pass ``inputs``
    directly. Supplying both or neither is an error. ``expected_outputs`` is
    always required — the server never infers it.
    """
    if (inputs is None) == (from_assessment is None):
        raise _http.ApiError("pass exactly one of inputs= or from_assessment=")
    payload: dict[str, Any] = {"expected_outputs": expected_outputs}
    if from_assessment is not None:
        payload["from_assessment"] = from_assessment
    else:
        payload["inputs"] = inputs
    return _client(api_key, endpoint).post(f"/api/v1/valsets/{valset_id}/entries", json=payload)


def delete_entry(
    entry_id: str, *, api_key: str | None = None, endpoint: str | Endpoints | None = None
) -> dict[str, Any]:
    """Retire an entry (versioned, not a hard delete)."""
    _client(api_key, endpoint).delete(f"/api/v1/valsets/entries/{entry_id}")
    return {"deleted": entry_id}


def _client(api_key: str | None, endpoint: str | Endpoints | None) -> _http.ApiClient:
    cfg = configuration.get_config()
    addresses = _account.endpoints(endpoint, cfg.endpoints if cfg else None)
    resolved_key = _account.api_key(api_key, addresses.app, cfg.api_key if cfg else None)
    if not resolved_key:
        raise _http.ApiError(_account.missing_key_message(addresses.app))
    return _http.ApiClient(resolved_key, addresses)
