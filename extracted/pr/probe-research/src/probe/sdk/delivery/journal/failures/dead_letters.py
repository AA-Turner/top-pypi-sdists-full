"""Dead letters: the one record every write moved to failed/ leaves (B2), and the cause it is
counted under in `outbox.drained` and `sdk.delivery.summary` (B3)."""

from __future__ import annotations

from typing import Any

from probe.foundation.compat.compat import StrEnum
from probe.sdk import errors, routes

#: How much of a dead letter's error its record keeps (`dead_letters.json`).
DEAD_LETTER_ERROR_CHARS = 300
#: The most causes one event names; the rest are summed under `OTHER_CAUSES`, so they still add
#: up to `dead_lettered`.
MAX_CAUSES = 10
OTHER_CAUSES = "other"
#: The most causes one process's live tally keeps (`count_cause`); later new ones are added to
#: `OTHER_CAUSES`, so a long run failing many ways cannot grow it without end.
MAX_TALLY_CAUSES = 100
#: A `dead_letters.json` record no drain has counted yet (the waiting room's, a torn file's): the
#: outbox worker's next pass counts it and clears the flag (`take_unreported_dead_letters`). An older CLI keeps the
#: field as it keeps any it does not know.
UNREPORTED = "unreported"
#: The server's header value when it named no reason (research-os PR1): not a reason.
_UNSPECIFIED = "unspecified"


class RefusalReason(StrEnum):
    """Why this client dead-lettered a write, when the server's answer named no reason."""

    FOREIGN_RUN_WRITE = errors.FOREIGN_RUN_WRITE  # a per-run token's write for another run
    ADOPTED_ROUTE_REFUSED = "adopted_route_refused"  # an adopted credential's route its login may not send
    CREDENTIAL_BLOCKED = "credential_blocked"  # the upload held a credential
    UNROUTABLE_ENDPOINT = "unroutable_endpoint"  # pinned to a server no credential here reaches
    NOT_PROBES_API = "not_probes_api"  # the API address is not Probe's API (C3)
    WORKSPACE_LOCKED = "workspace_locked"  # the workspace refuses this person's writes
    UPLOAD_REFUSED = "upload_refused"  # a presigned upload URL refused
    NO_SUCH_RUN = "no_such_run"  # the server's "run not found"
    INVALID_REQUEST = "invalid_request"  # the server's field-by-field 422
    IN_TRASH = "in_trash"  # the server's trash notice
    RETRIES_EXHAUSTED = "retries_exhausted"  # failed transiently past its day of patience
    STAGED_COPY_MISSING = "staged_copy_missing"  # a waiting upload's copy is gone
    RECORD_UNREADABLE = "record_unreadable"  # a waiting upload's record does not parse
    PROMOTION_FAILED = "promotion_failed"  # a waiting upload's promotion raised
    TORN = "torn"  # an op file a power cut left empty or unparseable


def get_refusal_reason(exc: BaseException) -> str:
    """The reason a failed write is dead-lettered under: the server's, else this client's
    (`RefusalReason`), else ``unclassified_<status>``."""
    from probe.sdk.delivery.ops.classify import classify
    from probe.sdk.delivery.outbox.drain.adoption import AdoptedRouteRefused
    from probe.sdk.secret_gate import CredentialBlocked

    # Only a Probe error's reason, and only a code's shape: other exceptions' `.reason` (ssl,
    # unicode errors) is free text that would reach telemetry as a key.
    named = exc.reason if isinstance(exc, errors.RosError) else None
    if errors.is_refusal_code(named) and named != _UNSPECIFIED:
        return str(named)
    reasons = (
        (AdoptedRouteRefused, RefusalReason.ADOPTED_ROUTE_REFUSED),
        (CredentialBlocked, RefusalReason.CREDENTIAL_BLOCKED),
        (errors.UnroutableEndpointError, RefusalReason.UNROUTABLE_ENDPOINT),
        (errors.InvalidEndpointError, RefusalReason.NOT_PROBES_API),
        (errors.WorkspaceLockedError, RefusalReason.WORKSPACE_LOCKED),
        (errors.UploadRefused, RefusalReason.UPLOAD_REFUSED),
    )
    for cls, reason in reasons:
        if isinstance(exc, cls):
            return reason.value
    if errors.names_no_such_run(exc):
        return RefusalReason.NO_SUCH_RUN.value
    if errors.names_invalid_request(exc):
        return RefusalReason.INVALID_REQUEST.value
    if errors.is_trash_refusal(exc):
        return RefusalReason.IN_TRASH.value
    if isinstance(exc, Exception) and classify(exc) == "transient":
        return RefusalReason.RETRIES_EXHAUSTED.value
    return f"unclassified_{getattr(exc, 'status', None) or 'none'}"


def get_op_route(op: dict | None) -> str:
    """An op's own route (``"POST /v1/runs/{run}/timeline/events"``), or its kind when it is not one
    request (an upload)."""
    op = op if isinstance(op, dict) else {}
    if op.get("method") and op.get("path"):
        return routes.get_route_template(str(op["method"]), str(op["path"]))
    return str(op.get("kind") or "unknown")


def make_dead_letter(
    op: dict | None,
    *,
    error: str,
    reason: str,
    exc: BaseException | None = None,
    op_id: str | None = None,
) -> dict:
    """THE record of one write moved to failed/ (settle, the waiting room, a torn file): what
    `dead_letters.json`, the drain's report and both telemetry events read. ``exc``: the failure,
    when there was one (its status, the route that failed, the three caller flags)."""
    op = op if isinstance(op, dict) else {}
    exc_route = getattr(exc, "route", None)
    return {
        "run_ref": op.get("run_ref"),
        "op_id": op_id if op_id is not None else op.get("op_id"),
        "error": str(error)[:DEAD_LETTER_ERROR_CHARS],
        "status": getattr(exc, "status", None),
        "route": exc_route if isinstance(exc_route, str) and exc_route else get_op_route(op),
        "reason": reason,
        # The server's own "run not found", told apart from every other 404 (a run token's
        # refusal, a swept upload, R2): those lose writes for our reasons.
        "no_such_run": exc is not None and errors.names_no_such_run(exc),
        # ...and the server's refusal of what the caller sent: a malformed name, or a page the page
        # rules refused for its text (judged on this answer, never an older CLI's stamp). A name refused
        # here before any send (`UnsendableName`, the old spool's) is the caller's too: never a write we lost.
        "invalid_request": exc is not None and (errors.names_invalid_request(exc) or _is_page_text_refusal(op, exc)
                                                or isinstance(exc, errors.UnsendableName)),
        # ...and the server's trash notice: the caller trashed what the write was for.
        "in_trash": exc is not None and errors.is_trash_refusal(exc),
    }


def _is_page_text_refusal(op: dict, exc: BaseException) -> bool:
    """`op_handler.get_page_text_refusal`, imported only for a 422: a training process's other refusals never load it."""
    if not isinstance(exc, errors.ValidationError) or getattr(exc, "status", None) != 422:
        return False
    from probe.sdk.delivery.ops.op_handler import get_page_text_refusal

    return get_page_text_refusal(op, exc) is not None


def get_cause_key(record: dict) -> str:
    """``"<status|none> <METHOD> <route> <reason>"``, e.g. ``"404 POST /v1/runs/{run}/timeline/events
    foreign_run_write"``. A record an older release wrote names neither route nor reason."""
    status = record.get("status") or "none"
    route = record.get("route") or "unknown"
    reason = record.get("reason") or f"unclassified_{status}"
    return f"{status} {route} {reason}"


def count_cause(tally: dict[str, int], record: dict) -> None:
    """Add one dead letter to ``tally`` under its cause, or under `OTHER_CAUSES` once the tally
    holds `MAX_TALLY_CAUSES` causes."""
    key = get_cause_key(record)
    if key not in tally and len(tally) >= MAX_TALLY_CAUSES:
        key = OTHER_CAUSES
    tally[key] = tally.get(key, 0) + 1


def cap_causes(tally: dict[str, Any]) -> dict[str, int] | None:
    """``tally`` with at most `MAX_CAUSES` keys: the most frequent, the rest summed under
    `OTHER_CAUSES`, so the total still matches. None when empty."""
    counts = {key: int(value) for key, value in tally.items() if int(value) > 0}
    if len(counts) <= MAX_CAUSES:
        return counts or None
    other = counts.pop(OTHER_CAUSES, 0)  # already folded by `count_cause`: added, never ranked
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    kept = dict(ranked[: MAX_CAUSES - 1])
    kept[OTHER_CAUSES] = other + sum(value for _, value in ranked[MAX_CAUSES - 1:])
    return kept
