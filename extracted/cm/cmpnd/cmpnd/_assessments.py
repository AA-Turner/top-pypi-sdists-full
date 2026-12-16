"""Assessment HTTP calls behind ``cmpnd.Client``'s assessment methods.

Private helpers: the public surface is ``create_assessment`` /
``list_assessments`` / ``get_assessment`` on :class:`cmpnd.Client`, which
delegate here with the client's credentials. Each function reaches one backend
route over the shared ``_http`` transport. An omitted ``conclusion`` is
``"neutral"`` — neither affirming nor disputing the trace.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

from cmpnd_ingest.endpoints import Endpoints

from . import _account, _http, configuration, programs

Conclusion = Literal["up", "down", "neutral"]


def create(
    trace_id: str,
    *,
    conclusion: Conclusion = "neutral",
    body: str | None = None,
    annotations: Sequence[tuple[str, str, str]] | None = None,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> dict[str, Any]:
    """Record one judgement of a trace and return the created assessment.

    ``conclusion`` affirms (``"up"``), disputes (``"down"``), or neither
    (``"neutral"``, the default). ``annotations`` are ``(kind, ref, note)``
    tuples where ``kind`` is ``"span"`` (``ref`` is a span id) or ``"output"``
    (``ref`` is an RFC 6901 JSON pointer such as ``/trends/2``); the tuple order
    matches the CLI's ``--annotate KIND REF NOTE``. The server rejects a target
    that does not belong to the trace. ``api_key`` / ``endpoint`` override the
    configured credentials for this call.
    """
    payload: dict[str, Any] = {"trace_id": trace_id, "conclusion": conclusion}
    if body is not None:
        payload["body"] = body
    if annotations:
        payload["annotations"] = [{"kind": kind, "ref": ref, "note": note} for kind, ref, note in annotations]
    return _client(api_key, endpoint).post("/api/v1/assessments", json=payload)


def list(
    program: str | None = None,
    *,
    trace_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
    api_key: str | None = None,
    endpoint: str | Endpoints | None = None,
) -> dict[str, Any]:
    """List assessments by program or by trace, newest first.

    Pass exactly one of ``program`` (every assessment of that program, named by its
    name or ``p_`` id) or ``trace_id`` (only that trace's assessments). Returns
    ``{"assessments": [...], "total": N, "limit", "offset", "has_more"}``.
    ``limit`` (max rows) and ``offset`` (skip this many) page the full set — the
    server clamps ``limit`` to at most 200.
    """
    if program is not None and trace_id is not None:
        raise ValueError("pass exactly one of program or trace_id")
    client = _client(api_key, endpoint)
    if trace_id is not None:
        scope: dict[str, str] = {"trace_id": trace_id}
    elif program is not None:
        scope = {"program": programs.program_id_for(client, program)}
    else:
        raise ValueError("pass exactly one of program or trace_id")
    params = {**scope, "limit": str(limit), "offset": str(offset)}
    return client.get("/api/v1/assessments", params=params)


def get(assessment_id: str, *, api_key: str | None = None, endpoint: str | Endpoints | None = None) -> dict[str, Any]:
    """Fetch one assessment with its annotations."""
    return _client(api_key, endpoint).get(f"/api/v1/assessments/{assessment_id}")


def delete(assessment_id: str, *, api_key: str | None = None, endpoint: str | Endpoints | None = None) -> None:
    """Delete one assessment. Raises ``ApiError`` (404) if it does not exist."""
    _client(api_key, endpoint).delete(f"/api/v1/assessments/{assessment_id}")


def _client(api_key: str | None, endpoint: str | Endpoints | None) -> _http.ApiClient:
    cfg = configuration.get_config()
    addresses = _account.endpoints(endpoint, cfg.endpoints if cfg else None)
    resolved_key = _account.api_key(api_key, addresses.app, cfg.api_key if cfg else None)
    if not resolved_key:
        raise _http.ApiError(_account.missing_key_message(addresses.app))
    return _http.ApiClient(resolved_key, addresses)
