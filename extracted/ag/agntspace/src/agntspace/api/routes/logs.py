"""Error log API — query + state-machine actions."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

log = logging.getLogger(__name__)

router = APIRouter(prefix="/logs", tags=["logs"])


def _get_logger(request: Request):
    el = getattr(request.app.state, "error_logger", None)
    if not el:
        raise HTTPException(status_code=503, detail="Error logger not initialized")
    return el


# ─── Action bodies ────────────────────────────────────────────────


class AcknowledgeRequest(BaseModel):
    note: str = ""


class SnoozeRequest(BaseModel):
    hours: float = 24.0
    note: str = ""


class WontfixRequest(BaseModel):
    reason: str


class NoteRequest(BaseModel):
    text: str = ""


class LinkRequest(BaseModel):
    link_type: str = "url"  # commit | decision | pr | url
    link_url: str


class ResolveByFingerprintRequest(BaseModel):
    """Optional body for ``POST /api/logs/resolve-by-fingerprint/{fp}``.

    All fields optional — minimal call is ``{}`` (resolve, no link, no note).
    Provide ``link_url`` + ``link_type`` to attach a fix reference to
    every affected row; provide ``note`` to add a free-text resolution
    note to each row's note log.
    """

    note: str = ""
    link_url: str = ""
    link_type: str = "url"  # commit | decision | pr | url


class AuditStaleRequest(BaseModel):
    """Optional body for ``POST /api/logs/audit-stale``.

    All fields optional — bare ``{}`` runs the classifier without
    auto-resolving anything (analysis-only). Pass ``auto_resolve=True``
    to chain into bulk-resolve on the named buckets. The default
    auto-resolve target list is conservative — only ``likely_stale``
    is auto-resolved by default since ``transient`` is debatable
    (the row IS the audit trail of a real provider failure).
    """

    auto_resolve: bool = False
    buckets: list[str] = ["likely_stale"]  # which buckets to auto-resolve
    note: str = ""  # appended to each auto-resolved row's note log
    limit: int = 500  # max rows to inspect per call


# ─── Routes ───────────────────────────────────────────────────────


@router.get("")
async def get_errors(
    request: Request,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    level: str = Query(""),
    source: str = Query(""),
    resolved: bool | None = Query(None),
    state: str = Query("", description="active|acknowledged|snoozed|resolved|verified|wontfix"),
    since: str = Query(""),
    fingerprint: str = Query(
        "",
        description=(
            "Exact 16-char sha256 fingerprint hash. Use to find every "
            "row that belongs to the same root-cause class — pair with "
            "POST /resolve-by-fingerprint/{fp} to bulk-clean after a fix."
        ),
    ),
    error_type: str = Query("", description="Exact class name (e.g. TimeoutError, KeyError)"),
    request_path: str = Query("", description="Substring match on the originating route"),
) -> dict:
    el = _get_logger(request)
    filters = dict(
        level=level, source=source, resolved=resolved, state=state, since=since,
        fingerprint=fingerprint, error_type=error_type, request_path=request_path,
    )
    errors = await el.get_errors(limit=limit, offset=offset, **filters)
    # `count` is this page. `total` is every row the filter matches, so a
    # caller that asks "how many active errors?" is not told the page size.
    total = await el.count_errors(**filters)
    _annotate(request, errors)
    return {
        "errors": errors,
        "count": len(errors),
        "total": total,
        "offset": offset,
        "limit": limit,
    }


def _annotate(request: Request, rows: list[dict]) -> None:
    """Rule 26 — /logs is where a user goes SPECIFICALLY to find out what
    broke, so a row that shows only a message and a traceback is this rule's
    worst case. Same catalog as /pipeline and /work-queue: one error, one
    explanation, wherever it surfaces — including the single-entry read a
    shared `/logs?error=<id>` link opens (2026-10-02), which used to come back
    without one."""
    from agntspace.automation.remediation import annotate_remediation

    annotate_remediation(
        rows,
        getattr(request.app.state, "remediation_catalog", None),
        # An error-log row has no reason CODE — the signal is entirely in the
        # exception class + message, so match on those and leave `reason` out
        # of the signal slot (it is a free-text note here, not a code).
        signal_keys=("error_type",),
        error_keys=("traceback", "message", "error_type"),
    )


@router.get("/stats")
async def get_stats(request: Request) -> dict:
    return await _get_logger(request).get_stats()


@router.get("/{error_id}")
async def get_error(request: Request, error_id: int) -> dict:
    entry = await _get_logger(request).get_error(error_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Error not found")
    _annotate(request, [entry])
    return entry


@router.post("/{error_id}/resolve")
async def resolve_error(request: Request, error_id: int, body: NoteRequest | None = None) -> dict:
    note = body.text if body else ""
    ok = await _get_logger(request).resolve_error(error_id, note=note)
    if not ok:
        raise HTTPException(status_code=404, detail="Error not found")
    return {"status": "resolved", "id": error_id}


@router.post("/{error_id}/acknowledge")
async def acknowledge_error(request: Request, error_id: int, body: AcknowledgeRequest | None = None) -> dict:
    note = body.note if body else ""
    ok = await _get_logger(request).acknowledge_error(error_id, note=note)
    if not ok:
        raise HTTPException(status_code=404, detail="Error not found")
    return {"status": "acknowledged", "id": error_id}


@router.post("/{error_id}/snooze")
async def snooze_error(request: Request, error_id: int, body: SnoozeRequest) -> dict:
    if body.hours <= 0:
        raise HTTPException(status_code=422, detail="hours must be > 0")
    ok = await _get_logger(request).snooze_error(error_id, hours=body.hours, note=body.note)
    if not ok:
        raise HTTPException(status_code=404, detail="Error not found")
    return {"status": "snoozed", "id": error_id, "hours": body.hours}


@router.post("/{error_id}/unsnooze")
async def unsnooze_error(request: Request, error_id: int) -> dict:
    """Manual unsnooze — flip snoozed → active before the timer expires.

    Used by the UI's "wake now" icon button on snoozed rows. Mirrors the
    heartbeat's automatic expire_snoozes() but for the user-triggered
    case where the underlying issue resurfaced and the user wants it
    back in the active queue immediately rather than waiting for the
    snooze timer.
    """
    ok = await _get_logger(request).unsnooze_error(error_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Error not found or not snoozed")
    return {"status": "unsnoozed", "id": error_id}


@router.post("/{error_id}/wontfix")
async def wontfix_error(request: Request, error_id: int, body: WontfixRequest) -> dict:
    if not body.reason or not body.reason.strip():
        raise HTTPException(status_code=422, detail="reason is required")
    ok = await _get_logger(request).wontfix_error(error_id, reason=body.reason)
    if not ok:
        raise HTTPException(status_code=404, detail="Error not found")
    return {"status": "wontfix", "id": error_id}


@router.post("/{error_id}/note")
async def add_note(request: Request, error_id: int, body: NoteRequest) -> dict:
    if not body.text or not body.text.strip():
        raise HTTPException(status_code=422, detail="text is required")
    ok = await _get_logger(request).add_note(error_id, text=body.text)
    if not ok:
        raise HTTPException(status_code=404, detail="Error not found")
    return {"status": "noted", "id": error_id}


@router.post("/{error_id}/link")
async def link_fix(request: Request, error_id: int, body: LinkRequest) -> dict:
    if not body.link_url or not body.link_url.strip():
        raise HTTPException(status_code=422, detail="link_url is required")
    ok = await _get_logger(request).link_fix(error_id, link_type=body.link_type, link_url=body.link_url)
    if not ok:
        raise HTTPException(status_code=404, detail="Error not found")
    return {"status": "linked", "id": error_id}


@router.post("/resolve-all")
async def resolve_all(request: Request) -> dict:
    count = await _get_logger(request).resolve_all()
    return {"status": "resolved", "count": count}


@router.post("/audit-stale")
async def audit_stale(
    request: Request,
    body: AuditStaleRequest | None = None,
) -> dict:
    """Classify every active error_logs row into bucket {likely_stale,
    transient, current} and optionally bulk-resolve the first two.

    Closes the "another stale row" recurrence (5+ historical errors
    surfaced in /logs that turned out to be artifacts of bugs since
    fixed OR transient provider failures since resolved). The user
    has no signal in /logs telling them which active rows still
    represent real risks; this route classifies every active row + (when
    asked) auto-resolves the buckets with high enough confidence.

    Classification logic lives in ``infra/error_audit.py`` as a pure
    function over each row + read-only access to current source files.
    Analysis-only mode (no body OR auto_resolve=false) NEVER mutates
    rows. Auto-resolve mode groups stale + transient rows by
    fingerprint AND calls ``resolve_by_fingerprint`` for each group.

    Returns ``{total, by_bucket: {likely_stale, transient, current},
    auto_resolved: {count, fingerprints}}``. Empty auto_resolved when
    auto_resolve=false (analysis-only).

    Response is intentionally verbose — UI / CLI render the per-row
    evidence so the user can audit the classifier's decisions before
    acting on a follow-up auto-resolve call.
    """
    from agntspace.infra.error_audit import (
        _VALID_BUCKETS,
        audit_rows,
        classified_to_dict,
        partition_by_bucket,
    )

    settings = body or AuditStaleRequest()
    el = _get_logger(request)

    # Inspect all active + acknowledged rows; snoozed/wontfix/resolved
    # are deliberately skipped (snoozed = user deferred, wontfix =
    # already triaged, resolved = closed). Limit is generous because
    # this is a one-shot audit, not a polled surface.
    limit = max(1, min(settings.limit, 2000))
    active_rows = await el.get_errors(state="active", limit=limit)
    ack_rows = await el.get_errors(state="acknowledged", limit=limit)
    rows = active_rows + ack_rows

    classified = audit_rows(rows)
    by_bucket = partition_by_bucket(classified)

    response: dict = {
        "total": len(classified),
        "scanned_rows": len(rows),
        "by_bucket": {
            bucket: [classified_to_dict(r) for r in by_bucket[bucket]]
            for bucket in _VALID_BUCKETS
        },
        "counts": {
            bucket: len(by_bucket[bucket]) for bucket in _VALID_BUCKETS
        },
        "auto_resolved": {"count": 0, "fingerprints": []},
    }

    if not settings.auto_resolve:
        return response

    # Validate requested buckets — auto-resolving `current` would be
    # the canonical foot-gun this whole route exists to prevent.
    requested = set(settings.buckets or [])
    invalid = requested - set(_VALID_BUCKETS)
    if invalid:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Invalid bucket name(s): {sorted(invalid)}. "
                f"Valid buckets: {list(_VALID_BUCKETS)}"
            ),
        )
    if "current" in requested:
        raise HTTPException(
            status_code=422,
            detail=(
                "Auto-resolving the `current` bucket is forbidden — those "
                "rows MAY still represent active risks. Review manually + "
                "call /resolve-by-fingerprint for each one you're sure about."
            ),
        )

    # Collect distinct fingerprints from the requested buckets so we
    # call resolve_by_fingerprint once per fingerprint (not once per
    # row). Same fingerprint could appear across both buckets in
    # pathological cases (rare); dedup safely.
    fingerprints: list[str] = []
    seen: set[str] = set()
    for bucket_name in requested:
        for crow in by_bucket.get(bucket_name, []):
            if crow.fingerprint and crow.fingerprint not in seen:
                seen.add(crow.fingerprint)
                fingerprints.append(crow.fingerprint)

    note_text = settings.note or (
        "Auto-resolved by audit-stale endpoint — buckets: "
        + ", ".join(sorted(requested))
    )

    total_resolved = 0
    for fp in fingerprints:
        try:
            result = await el.resolve_by_fingerprint(fp, note=note_text)
            total_resolved += int(result.get("count", 0))
        except Exception:
            log.exception("audit_stale: bulk resolve failed for fp=%s", fp)

    response["auto_resolved"] = {
        "count": total_resolved,
        "fingerprints": fingerprints,
        "buckets": sorted(requested),
    }
    return response


@router.post("/resolve-by-fingerprint/{fingerprint}")
async def resolve_by_fingerprint(
    request: Request,
    fingerprint: str,
    body: ResolveByFingerprintRequest | None = None,
) -> dict:
    """Bulk-resolve every active/acknowledged row matching a fingerprint.

    Closes the housekeeping gap between ``/{id}/resolve`` (one row) and
    ``/resolve-all`` (every active row, including unrelated fresh ones).
    When an architectural fix ships, every error_logs row hashed by the
    fixed bug's fingerprint becomes stale — this endpoint resolves them
    all in one call with optional fix-link + resolution note attachment.

    Path param ``fingerprint`` is the 16-char sha256 hash returned by
    ``compute_fingerprint(source, error_type, message)``. Snoozed,
    wontfix, and already-resolved rows are skipped (idempotent).

    Returns ``{status, count, fingerprint, ids}`` so the UI can refresh
    the affected rows AND surface which ids transitioned.
    """
    fp = (fingerprint or "").strip()
    if not fp:
        raise HTTPException(status_code=422, detail="fingerprint is required")
    # Fingerprints are deterministic sha256[:16] — reject anything else
    # loudly so a typo doesn't silently no-op against an empty match.
    if len(fp) != 16 or not all(c in "0123456789abcdef" for c in fp):
        raise HTTPException(
            status_code=422,
            detail=(
                "fingerprint must be a 16-character lowercase hex string "
                "(e.g. '5d2b55965e585b0e')"
            ),
        )
    result = await _get_logger(request).resolve_by_fingerprint(
        fp,
        note=body.note if body else "",
        link_url=body.link_url if body else "",
        link_type=body.link_type if body else "url",
    )
    return {"status": "resolved", **result}


@router.delete("/cleanup")
async def cleanup(request: Request, older_than_days: int = Query(30, ge=1)) -> dict:
    count = await _get_logger(request).delete_old(older_than_days)
    return {"status": "cleaned", "deleted": count}
