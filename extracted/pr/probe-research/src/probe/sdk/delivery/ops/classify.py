"""classify a failed op -- transient, permanent, auth or idempotent -- including the dead-letter matchers that ask the server."""

from __future__ import annotations
import os
import re
from typing import Any, Callable
from ... import errors
from ....foundation.safe_warn import safe_warn as _diagnostics
from ...secret_gate import CredentialBlocked
from ...routes import get_route_template

# Transient-when-status statuses beyond the typed transport/server errors.
_TRANSIENT_STATUSES = {408, 429}

#: Statuses meaning "not ever", not "not now". 501 only: RFC 9110 says the server does
#: not SUPPORT the method (cacheable by default). Named explicitly because every other
#: 5xx is a transient hiccup worth retrying.
_PERMANENT_STATUSES = {501}

#: How long one op may keep failing transiently, from its first failure on the wall clock,
#: before the drain treats it as permanent (plan 0.6), so one poison op cannot park its run's
#: writes forever. A count let the poll rate decide; a day outlasts any outage worth waiting out.
TRANSIENT_BUDGET_SECONDS = 24 * 60 * 60.0


#: The server's answer when another write of the same run held its write lock past the wait (`MetricWriteBusy`,
#: `app/runs/telemetry/errors.py:61`): a 503 with a 1-2 s Retry-After, from a server that is up.
WRITE_BUSY_DETAIL = "concurrent telemetry write"


def is_write_busy(exc: BaseException) -> bool:
    """Whether ``exc`` is the server's busy-lock answer: retried within seconds, never a climbing backoff."""
    detail = getattr(exc, "detail", None)
    return getattr(exc, "status", None) == 503 and isinstance(detail, str) and detail.startswith(WRITE_BUSY_DETAIL)


def _transient_budget_seconds() -> float:
    """Read at failure time (rare) so a test or operator can change it without a reload;
    a malformed value warns and keeps the default."""
    raw = os.environ.get("PROBE_OUTBOX_TRANSIENT_BUDGET_SEC")
    if raw:
        try:
            return max(0.0, float(raw))
        except ValueError:
            # Read inside a drain: a plain warnings.warn raises under -W error.
            _diagnostics.warn(
                f"ignoring malformed PROBE_OUTBOX_TRANSIENT_BUDGET_SEC={raw!r}; "
                "expected seconds as a float",
                stacklevel=2,
            )
    return TRANSIENT_BUDGET_SECONDS


def _failing_for_seconds(op: dict, now: float) -> float:
    """Seconds since this op FIRST failed transiently. Stamps ``first_failed_at`` (epoch
    seconds) on the op the first time, so the clock survives rewrites, worker restarts
    and reboots."""
    first = op.get("first_failed_at")
    if not isinstance(first, (int, float)) or isinstance(first, bool):
        op["first_failed_at"] = now
        return 0.0
    return max(0.0, now - float(first))


#: A refused queued write's dead-letter cause when its 403 names no code of its own.
_FORBIDDEN = "write_forbidden"


#: The 403 refusal codes of a team setting only an admin changes (the app's `errors.py` of each feature): a queued
#: write refused with one waits for a person (`SETTING_REFUSAL_KEY`), never re-sent by itself.
SETTING_REFUSALS = frozenset({errors.DECISIONS_OFF, errors.THREADS_OFF})


def get_access_refusal(exc: errors.ScopeError, what: str) -> errors.ValidationError:
    """A queued command write's 403 (`note_change`, a keyed `decision add`) as a dead letter naming its
    cause: no edit access, a team switch that is off (`decisions_off`), a role changed while it
    waited. Online the same 403 was the command's error; read as a bad login it would park every
    write under the credential (`classify`'s "auth") for a refusal about this one write."""
    detail = exc.detail
    named = (exc.reason, getattr(exc.server_message, "code", None), detail.get("code") if isinstance(detail, dict) else None,
             detail if isinstance(detail, str) else None)
    reason = next((code for code in named if errors.is_refusal_code(code)), _FORBIDDEN)
    refusal = errors.ValidationError(
        f"{what} refused by Probe (403 {reason}): {exc}. It is kept in this dead letter; "
        "`probe outbox retry` sends it again once that is fixed.", status=403)
    refusal.reason = reason
    return refusal


def classify(exc: Exception) -> str:
    """``transient`` | ``permanent`` | ``auth`` | ``idempotent`` for one failure.

    Phase-agnostic core; the phase-AWARE cases (404 after a ``have`` dedup, the
    superseded-confirm race) are handled where the phase is known -- inside
    ``Client.upload_fingerprinted`` -- and never reach this classifier.
    Anything that is not a typed client error counts as transient: our own bug
    must park the queue, not destroy data.
    """
    if isinstance(exc, CredentialBlocked):
        return "permanent"
    if isinstance(exc, errors.UnroutableEndpointError):
        # Checked BEFORE AuthError (its parent). "auth" means a login would fix it, so
        # the drainer parks the queue; an op pinned to an endpoint no credential here can
        # satisfy is not that, and parking stops every op behind it, including those for
        # the logged-in endpoint. Dead-letter it: visible in `probe outbox status`,
        # retryable with `probe outbox retry` if the endpoint becomes reachable.
        return "permanent"
    if isinstance(exc, errors.WorkspaceLockedError):
        # Checked BEFORE ScopeError (its parent), same shape. "auth" parks the queue and is
        # right when the CREDENTIAL is wrong; this 403 says one DESTINATION is closed to
        # this person while every other queued op is deliverable. Parking would stall the
        # whole backlog behind one file bound for a workspace they are not on.
        return "permanent"
    if isinstance(exc, errors.UploadRefused):
        # A presigned upload's own capability was refused (#2073): no credential was sent,
        # so a login cannot fix it and parking stopped every write of the run. This upload
        # fails (recorded as failed); the rest goes on.
        return "permanent"
    if isinstance(exc, errors.InvalidEndpointError):
        # Not Probe's API (C3): no wait fixes the address, so a dead letter (`not_probes_api`, kept for the person),
        # never a write queued as if Probe may have it. Only Probe's own API behind a brief page in front may pass.
        from ...settings.hosted import is_hosted_api

        return "transient" if exc.status is not None and is_hosted_api(exc.base_url) else "permanent"
    if getattr(exc, "is_run_token_ended", False):
        # D19b: its run token ended for good. A sign-in cannot fix it, so it never parks the login's queue.
        return "permanent"
    if isinstance(exc, (errors.AuthError, errors.ScopeError)):
        return "auth"
    if isinstance(exc, errors.WorkspaceLimitError):
        # Checked BEFORE ValidationError (its parent). This computer's workspace limit was
        # refused (e.g. it names a deleted workspace): the same for every op, fixed by
        # `probe workspace limit`, not by the op. Kept queued and retried, exempt from the
        # transient budget in `drain`; dead-lettering would fail every queued write.
        return "transient"
    code = errors.get_idempotency_code(exc)
    if code == errors.IDEMPOTENCY_IN_PROGRESS:
        # The same key still runs on the server (E5): wait (`Retry-After`) and ask again.
        return "transient"
    if code == errors.IDEMPOTENCY_KEY_REUSED:
        # The key stored another request (E16): this op's own key, on a server that keys its route (and so
        # answers 409 while a request still runs, E6), means this op landed (an earlier body); else a dead
        # letter for a person (`_send_http_request` sets `is_own_key`).
        return "idempotent" if getattr(exc, "is_own_key", False) else "permanent"
    if isinstance(exc, errors.ConflictError):
        # `existing_id` on a retry reads as this op's own earlier delivery, except on its own kept key, which the
        # server would have replayed (`op_handler._mark_keyed_conflict`): then another row holds the natural key.
        return "idempotent" if exc.existing_id and not getattr(exc, "is_another_row", False) else "permanent"
    if isinstance(exc, errors.ValidationError):
        # Includes locally raised journal errors (missing staged bytes, unknown op kind)
        # with no HTTP status: retrying never satisfies them, and 'transient' would park
        # the drainer forever (perf review).
        return "permanent"
    if isinstance(exc, (errors.TransportError, errors.ServerError)):
        # A ServerError still carries the status; one 5xx means "never" (see
        # `_PERMANENT_STATUSES`). Checked before the blanket transient answer.
        if getattr(exc, "status", None) in _PERMANENT_STATUSES:
            return "permanent"
        return "transient"
    if isinstance(exc, errors.RosError):
        if exc.status in _TRANSIENT_STATUSES:
            return "transient"
        if exc.status in _PERMANENT_STATUSES:
            return "permanent"
        if exc.status is not None and 400 <= exc.status < 500:
            return "permanent"
        return "transient"
    return "transient"


def _run_exists_now() -> Callable[[dict], bool | None]:
    """`Journal.drop_unrecoverable`'s question, asked of the server now with each write's
    own credential (`_settings_for_op`), once per credential and run: True, False on the
    server's "run not found", None otherwise."""
    from urllib.parse import quote

    Client = delivery_client()

    answers: dict[tuple, bool | None] = {}

    def run_exists(op: dict) -> bool | None:
        context = op.get("context") if isinstance(op.get("context"), dict) else {}
        stamp = context.get("principal") if isinstance(context.get("principal"), dict) else {}
        if not stamp.get("fingerprint"):
            # Queued before writes named their credential (#2035): only today's login is
            # at hand and another team's login reads every run as absent. Cannot tell.
            return None
        key = (context.get("name"), context.get("base_url"), stamp.get("fingerprint"), str(op.get("run_ref")))
        if key in answers:
            return answers[key]
        answer: bool | None = None
        try:
            client = Client(settings=_settings_for_op(context or None), async_writes=False)
        except Exception:  # noqa: BLE001 -- no credential here: cannot tell
            answers[key] = None
            return None
        try:
            client.transport.request("GET", f"/v1/runs/{quote(str(op.get('run_ref')), safe='')}")
            answer = True
        except errors.NotFoundError as exc:
            answer = False if errors.names_no_such_run(exc) else None
        except Exception:  # noqa: BLE001 -- refused, away, in the trash: cannot tell
            answer = None
        finally:
            client.close()
        answers[key] = answer
        return answer

    return run_exists


#: The server's 409 for an edge whose exact (source, relation, target) exists
#: (`app/lineage/service.py`). Its OTHER 409 here, "run already has a genealogy parent",
#: names a DIFFERENT edge: a real conflict.
_EDGE_EXISTS = "lineage edge already exists"


def edge_already_exists(exc: Exception) -> bool:
    """Is this the server's "lineage edge already exists" 409 (the exact edge is there),
    not its other 409 on `POST /v1/edges` (a second genealogy parent, a DIFFERENT edge)?
    One rule for the outbox (`_edge_already_there`) and `probe lineage add`."""
    if not isinstance(exc, errors.ConflictError):
        return False
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    return str(detail.get("message") or exc).startswith(_EDGE_EXISTS)


def _edge_already_there(op: dict, exc: Exception) -> bool:
    """A queued ``POST /v1/edges`` the server answered "lineage edge already exists": the
    edge is recorded, so the write is done. Unlike the 409-with-existing_id rule, true on
    a FIRST attempt too (the conflict key is the whole edge). What the op carried beyond
    that (``reason``, ``meta``, ``provenance``) is NOT applied to the old edge; the
    delivery logs it (a dead letter would hold the outbox for a human over an annotation)."""
    if op.get("correlation"):
        return False
    if not is_http_op(op) or op.get("method") != "POST" or op.get("path") != "/v1/edges":
        return False
    return edge_already_exists(exc)


#: The server's 409 `code` for a paper add sent with ``if_source_absent`` whose source the project already
#: records (twin: app/knowledge/papers/router.py `PAPER_EXISTS`).
PAPER_EXISTS = "paper_exists"


def get_existing_paper_id(exc: BaseException) -> str | None:
    """The recorded paper's id when ``exc`` is the server's `paper_exists` 409, else None.
    One rule for the outbox (`_is_paper_recorded`) and `probe paper add`."""
    if not isinstance(exc, errors.ConflictError) or not exc.existing_id:
        return None
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    return str(exc.existing_id) if detail.get("code") == PAPER_EXISTS else None


def _is_paper_recorded(op: dict, exc: Exception) -> bool:
    """A queued paper add sent with ``if_source_absent`` that the server answered `paper_exists`: the paper
    is recorded, so the write is done, on a FIRST attempt too (D8, feedback 12-16 §4)."""
    route = get_route_template(op.get("method") or "", op.get("path"))
    if not is_http_op(op) or route != "POST /v1/projects/{id}/papers":
        return False
    body = op.get("body")  # a damaged or other op's body may be any JSON value
    is_flagged = isinstance(body, dict) and body.get("if_source_absent") is True
    return is_flagged and get_existing_paper_id(exc) is not None


#: On a dead letter the drain moved to failed/ for a first-attempt 409 naming ``existing_id``.
CONFLICT_KEY = "refused_as_conflict"


def _is_conflict_letter(op: dict) -> bool:
    """Whether ``op`` became a dead letter for a 409 naming ``existing_id`` on its first try
    (`CONFLICT_KEY`; a letter from before the mark: its `last_error`): that try did not land, so the
    same 409 again is the same natural-key conflict, never this write's own earlier delivery. A
    conflict letter sent again by itself (`auto_retries`) stays a dead letter."""
    if op.get(CONFLICT_KEY) is True:
        return True
    return str(op.get("last_error") or "").partition(": ")[0] == errors.ConflictError.__name__


class RefNotFound(Exception):
    """Probe answered a queued ref's lookup with no row (`_resolve_queued_run_ref`): the op handler re-raises the
    422 marked ``awaits_ref``, so it is never stamped a shape refusal (D8) and is retried until the row exists."""


def _resolve_queued_run_ref(
    client, ref: str | None, cache: dict[str, str], *, kind: str = "run"
) -> tuple[str, str] | None:
    """``(petname, uuid)`` for a run ref a 422 just rejected, or None to re-raise it (no ref, or one already an
    id). Enqueue never reads the run (async queues with no network), and every replayed route but one wants a
    uuid. Only after a 422, so the happy path pays nothing; cached per drain, never longer. A lookup Probe did
    not answer raises its error, so the op is retried rather than dead-lettered; a locked run's 402 (past the
    retention window) names its id; one it answered with no row raises `RefNotFound`.

    ``kind="project"``: a project's or experiment's slug instead (one namespace, `GET /v1/scopes?slug=`),
    which a queued `lineage add` end carries when its lookup went unanswered (outbox T9.12, D4)."""
    if not ref or _is_uuid(ref):
        return None
    # Per server and credential (T9.13): one pass may send for several queues, and a slug names a row per team.
    key = f"{_get_cache_owner(client)}|{ref if kind == 'run' else f'{kind}:{ref}'}"
    if key not in cache:
        try:
            row = client.get_run(ref) if kind == "run" else client.get_scope_by_slug(ref)
            cache[key] = str(row["id"])
        except Exception as exc:  # noqa: BLE001 -- the original 422 is the better error
            from ...errors import get_locked_run_id
            from ..sender.resend_rule import is_queueable

            locked_run_id = get_locked_run_id(exc)
            if locked_run_id is not None:
                # A run past the retention window: its read is locked, never its writes; the 402 names its id.
                cache[key] = locked_run_id
            elif is_queueable(exc):
                # The lookup itself went unanswered (a 5xx, no connection): the op stays queued and is
                # looked up again next drain, never dead-lettered on a 422 a lookup would have answered.
                raise
            else:
                raise RefNotFound(ref) from None
    return (ref, cache[key]) if cache[key] != ref else None


def _get_cache_owner(client) -> str:
    """Whose lookups a cached ref is: the client's server and a one-way name of its credential."""
    from ..outbox.drain.credentials import credential_fingerprint

    settings = getattr(client, "settings", None)
    return "|".join((str(getattr(settings, "base_url", "") or ""),
                     str(credential_fingerprint(getattr(settings, "token", None),
                                                getattr(settings, "ingest_token", None)) or "")))


#: The edge end types a queued `lineage add` may carry by slug or petname (`_resolve_queued_edge_ends`).
_EDGE_END_KINDS = frozenset({"run", "project"})


def _resolve_queued_edge_ends(client, method: str, path: str, body: Any, cache: dict[str, str]) -> dict | None:
    """A queued `POST /v1/edges` body a 422 just rejected, its run petname and project or experiment slug ends
    named by id (`_resolve_queued_run_ref`, which raises `RefNotFound`), or None to re-raise it. `lineage add`
    queues an end as typed when Probe did not answer its lookup (outbox T9.12, D4); the route takes only ids."""
    if method.upper() != "POST" or path.partition("?")[0] != "/v1/edges" or not isinstance(body, dict):
        return None
    resolved = dict(body)
    for side in ("source", "target"):
        kind = body.get(f"{side}_type")
        ref = body.get(f"{side}_id")
        if kind not in _EDGE_END_KINDS or not isinstance(ref, str) or _is_uuid(ref):
            continue
        named = _resolve_queued_run_ref(client, ref, cache, kind=kind)
        if named is None:
            return None
        resolved[f"{side}_id"] = named[1]
    return resolved if resolved != body else None


#: A queued write's project segment: a slug there was queued as typed when Probe did not answer its lookup.
_PROJECT_SEGMENT = re.compile(r"^/v1/projects/([^/?#]+)")
#: `reference remove`'s target, a project queued as typed too.
_REFERENCE_TARGET = re.compile(r"^(/v1/projects/[^/]+/references/)([^/?#]+)")


def _resolve_queued_scope_refs(client, path: str, body: Any, cache: dict[str, str]) -> tuple[str, Any] | None:
    """``(path, body)`` of a queued write a 422 just rejected, its project and experiment slugs named by id
    (`_resolve_queued_run_ref`, which raises `RefNotFound`), or None to re-raise it. A project, paper, plan or catalog write queues a slug
    as typed when Probe did not answer its lookup (outbox T9.13, D4); these routes take only ids. Only the
    segment is rewritten, never a match elsewhere in the path."""
    from ...routes import UNPLACED_PROJECT
    from .awaited import SCOPE_BODY_FIELDS

    resolved_path = path
    match = _PROJECT_SEGMENT.match(path)
    if match is not None and match.group(1) != UNPLACED_PROJECT and not _is_uuid(match.group(1)):
        named = _resolve_queued_run_ref(client, match.group(1), cache, kind="project")
        if named is None:
            return None
        resolved_path = f"/v1/projects/{named[1]}{path[match.end():]}"
    target = _REFERENCE_TARGET.match(resolved_path)
    if target is not None and not _is_uuid(target.group(2)):
        named = _resolve_queued_run_ref(client, target.group(2), cache, kind="project")
        if named is None:
            return None
        resolved_path = f"{target.group(1)}{named[1]}{resolved_path[target.end():]}"
    resolved_body = body
    bare = path.partition("?")[0]
    fields = next((names for pattern, names in SCOPE_BODY_FIELDS if pattern.match(bare)), ())
    if fields and isinstance(body, dict):
        resolved_body = dict(body)
        for field in fields:
            ref = body.get(field)
            if not isinstance(ref, str) or _is_uuid(ref):
                continue
            named = _resolve_queued_run_ref(client, ref, cache, kind="project")
            if named is None:
                return None
            resolved_body[field] = named[1]
    if resolved_path == path and resolved_body == body:
        return None
    return resolved_path, resolved_body


_URL_QUERY = re.compile(r"\?\S+")


def _redact(text: str) -> str:
    """Strip query strings from URLs in error text. A presigned PUT URL's query IS a
    signed, bearer-equivalent write capability; transport errors embed the full URL, and
    last_error is persisted to op files, status.json, doctor output and the drainer log
    (security review)."""
    # scanning disabled: return scrub_text(_URL_QUERY.sub("?<redacted>", text))
    return _URL_QUERY.sub("?<redacted>", text)
from probe.sdk.delivery.ops.ops import _is_uuid, delivery_client, is_http_op  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.credentials import _settings_for_op  # noqa: E402 -- pieces need each other; the front door loads this one first
