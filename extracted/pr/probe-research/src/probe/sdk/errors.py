"""SDK exceptions mapped from the Probe error contract.

The API returns a FastAPI envelope ``{"detail": <string | object>}``. 409 carries
an object ``{message, existing_id, suggestion?, deleted?}``; everything else is a
string or a validation error list. See ``CONTRACT.md`` (Error contract).
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from probe.foundation.server_messages import ServerMessage
    from probe.sdk.settings.sign_in_here import OtherMachineKey


def _import_server_messages():
    """`probe.foundation.server_messages`, on first use: the Probe service's start path imports
    this module and must import no vocabulary (tests/test_service_import_budget.py)."""
    from probe.foundation import server_messages

    return server_messages


class RosError(Exception):
    """Base for every client error."""

    #: Seconds the server asked us to wait before trying again (its
    #: ``Retry-After`` header), or None when it named none. A class default so
    #: every subclass -- including the ones built with their own signatures --
    #: carries it; the transport sets it on the instance it raises.
    retry_after: float | None = None
    #: True when the server answered with its TRASH notice (410 `in_trash`): the
    #: thing asked for exists and is in the trash. The transport sets it; the
    #: detail itself is the notice sentence by then, so this is how a caller
    #: tells "in the trash" from any other 410 (`client_too_old` included).
    in_trash: bool = False
    #: That notice's ``kind`` (run, group, experiment, project) and ``id``: WHICH thing is in the
    #: trash, never only the one asked for (a run's create resolving a trashed project). None
    #: without a notice, or from a server whose notice names neither.
    in_trash_kind: str | None = None
    in_trash_id: str | None = None
    #: The workspace uuid the API limited this request to when it answered 404 (its
    #: `X-Probe-Workspace-Limit-Applied` echo): the thing may exist outside it. The
    #: transport sets it and says so in the message.
    workspace_limit_applied: str | None = None
    #: What the server said in its error answer (`probe.foundation.server_messages`): its sentence,
    #: `code`, `message_id`, `action`. Set by the transport on every 4xx/5xx; None for a local error.
    server_message: ServerMessage | None = None
    #: Why it was refused, as one short code: the server's `X-Probe-Refusal` header
    #: (`unrecognised` when it is not a code), or this client's own (`ForeignRunWrite`).
    reason: str | None = None
    #: The request that failed, as a route's shape (`routes.get_route_template`): for an upload,
    #: the step that failed (its URL, its bytes or its confirm).
    route: str | None = None
    #: The `Idempotency-Key` the refused request went under, when it had one (the transport's
    #: `_add_refusal_cause`; `reads.report_error` names it for a reused one under a daemon).
    idempotency_key: str | None = None
    #: Set by the transport when the server refused the key as another computer's (401
    #: `credential_wrong_machine`, F1 D19): that computer as it named it. None otherwise.
    other_machine_key: OtherMachineKey | None = None
    #: Set by the transport on a 401 whose run token's generation ended (`X-Probe-Run-Token: ended`, plan O D19b): a
    #: sign-in cannot fix it, and a queued write pinned to that token is never sent again by itself.
    is_run_token_ended: bool = False
    def __init__(self, message: str, *, status: int | None = None, detail: Any = None):
        super().__init__(message)
        self.status = status
        self.detail = detail


class ProbeUninstalled(RosError):
    """Probe was uninstalled from this computer while this process ran on (vespper U-D5): a strict
    write is refused here, so its caller keeps its own copy. Nothing is sent or queued."""


class TransportError(RosError):
    """Network failure, timeout, or unreachable host (no HTTP status).

    ``unreachable`` is True when the request never reached the server (a
    connect failure or timeout), as opposed to a response that was lost.
    ``offline`` is True when an offline run's own transport refused it without
    trying: it says nothing about the server (the drain charges no attempt).
    ``is_untrusted``: a self-hosted server answered, with a certificate this computer does not trust (the message names
    what fixes it).
    ``retired_here``: this computer's own switch stopped it before the network (Probe off here, or its login refused
    for good); the line says what turns it on. ``unreachable`` is True as well: nothing was sent."""

    unreachable: bool = False
    retired_here: str | None = None
    is_untrusted: bool = False
    offline: bool = False


def get_retired_line(exc: BaseException | None) -> str | None:
    """What stopped ``exc``'s request on this computer and what turns Probe on (`TransportError.retired_here`), as a clause
    of a longer line; None for any other failure."""
    line = getattr(exc, "retired_here", None)
    return line.rstrip(".") if line else None


def describe_unreachable(exc: BaseException | None) -> str:
    """Why nothing reached Probe, as a clause: this computer's own switch, or the network."""
    return get_retired_line(exc) or "Probe could not be reached"


class InvalidEndpointError(RosError):
    """The API address is not Probe's API (C3): a known non-API Probe host (refused before sending), a redirect, or a
    web page where the API answers JSON. ``base_url`` is the address used; ``suggested_url`` the one to use, when known.
    Not CRITICAL (D31): `probe.init()` warns and records offline, unless `require_recording=True`."""

    def __init__(self, message: str, *, base_url: str, suggested_url: str | None = None, status: int | None = None):
        super().__init__(message, status=status)
        self.base_url = base_url
        self.suggested_url = suggested_url

    def __reduce__(self):
        # Rebuilt from its own arguments (`args` holds only the message); `__dict__` keeps status and the stop mark.
        return (_rebuild_invalid_endpoint, (str(self), self.base_url), self.__dict__)


def _rebuild_invalid_endpoint(message: str, base_url: str) -> InvalidEndpointError:
    return InvalidEndpointError(message, base_url=base_url)


#: What a CLI says under an `unreachable` TransportError: a network failure, never an answer about the project.
#: "This request", not "nothing": an earlier write of the same command may have landed.
UNREACHABLE_HINT = ("could not reach the Probe server (network: DNS, connection, TLS or timeout): this says nothing "
                    "about whether the project or ref exists. This request was not sent; fix the connection, then "
                    "run it again.")


class DeadlineExceeded(TransportError):
    """A caller's deadline ran out before this request could be (fully) sent.

    Raised by the transport inside a :func:`probe.sdk.delivery.transport.deadlines.deadline_scope`
    -- today only `Run.finish()`'s close budget. It says nothing about the
    SERVER: the request was never attempted, or was cut short by our own clock.
    So the outbox drain stops its pass on it WITHOUT charging the op an
    attempt, and the op keeps its place and its failure history for the
    detached worker. A TransportError subclass so every existing
    ``except TransportError`` still reads it as "not delivered, try later".

    ``sent`` is True when the request had fully left and only the RESPONSE was
    cut short: the server may have applied it, so the drain records the
    attempt (a replayed create whose 409 carries ``existing_id`` is then read
    as its own earlier delivery, not a conflict).
    """

    def __init__(self, message: str, *, sent: bool = False):
        super().__init__(message)
        self.sent = sent


class OfflineRunNotCreated(RosError):
    """An op of an OFFLINE run (plan 2.12) reached the drain before its run
    exists on the server: the run's create op has not been delivered (it is
    still queued, or was refused and sits in ``failed/``). Not the op's fault,
    so the drain stops the pass without charging it an attempt; ``probe sync``
    names the fix. ``waits_for``: the `local:` run it waits for, when one is named."""

    def __init__(self, message: str, *, waits_for: "str | None" = None, **kwargs: Any):
        super().__init__(message, **kwargs)
        self.waits_for = waits_for


class RunWaitsForChatProject(OfflineRunNotCreated):
    """A run's create waits on this machine for its chat's project (`create_waiting_run`, daemon-files-runs B4, D18):
    nothing a drain can change. The drain holds it on its run's lane (no attempt charged, never dead-lettered) and,
    when nothing else is left, exits as an idle one does: `probe session project set` wakes a drain (D20) and the rescue
    sweep is the backstop (P24). ``session_id``: the chat; ``home_mark``: its project record as this drain read it
    (`session_marker.get_session_home_mark`: None while unset, else one set for another Probe server or team), so a worker
    passes again only once it changed."""

    def __init__(self, message: str, *, session_id: str, home_mark: "str | None" = None):
        super().__init__(message)
        self.session_id = session_id
        self.home_mark = home_mark


class WaitsInOutbox(RosError):
    """A write queued without a send (outbox T9.13): it names a project or experiment whose create waits in this
    outbox, so it is sent after that create and bound to what it made, never to another row holding the slug; its
    experiment is unplaced (`~`), which only the drain places; or a version of a dataset it registers or reads is
    queued here, so it lands after that version (T9.22). Raised by a lookup of such a slug too."""


class HeldInDaemonOutbox(RosError):
    """A jailed daemon child's lookup of a project or experiment whose create waits in the daemon's outbox (review
    of #6849 R3-2): never looked up live, and a lookup cannot queue, so the command exits 1. A write naming the slug
    with no lookup queues instead (`errors.WaitsInOutbox`), kept behind that create (review of #6869)."""


class CreateRefused(RosError):
    """A write that names a project or experiment by the slug of a create Probe refused from this outbox, made
    while Probe did not answer (review of #6849 E2): not queued, since by the slug it would reach whoever holds it.
    Raised at append, before anything is written."""

    def __init__(self, message: str):
        super().__init__(message, status=409)


class AuthError(RosError):
    """401 - missing / invalid / revoked / expired credential, or membership gone."""

    #: True when there is no key at all: nobody signed in on this computer, none in the environment, nothing sent.
    #: Not a class of its own: messages print the class name, and scripts read them.
    is_signed_out: bool = False
    #: What signs this computer in again, when the refused key is its own login; None for any other key (a job's).
    sign_in_again: str | None = None


class UnroutableEndpointError(AuthError):
    """A queued op is pinned to an endpoint no credential here can satisfy.

    NOT "log in and this works": the op was recorded against an endpoint the
    named context does not name -- a local test server on an ephemeral port,
    another tenant's context that was since removed -- so no login for the
    CURRENT context can ever produce a credential for it, and refusing to send
    this context's token to that host is the point (a token issued for
    endpoint A must not reach pinned host B).

    An AuthError subclass so every `except AuthError` still catches it, and a
    distinct type so `classify` can call it permanent rather than parking the
    whole queue behind an op that will never move.
    """


class ScopeError(RosError):
    """403 - valid credential but insufficient scope/role."""


#: The server marks a workspace-write refusal with this in `detail.code`. A bare
#: 403 cannot be told apart from "this token lacks the write scope", and the two
#: need OPPOSITE handling -- see WorkspaceLockedError.
WORKSPACE_WRITE_DENIED = "workspace_write_denied"

#: The server marks a refused generation press with this in a 409's
#: `detail.code`: the team's page generation is switched off (research-os 0245),
#: so NOTHING was queued. A definite answer, unlike a lost acknowledgement.
GENERATION_PAUSED = "generation_paused"

#: The same refusal for ONE workspace (`probe workspace generation <workspace> off`): the
#: team's generation still runs, so never report it as the team paused. The server's message
#: says where to turn it on.
WORKSPACE_GENERATION_OFF = "workspace_generation_off"


class WorkspaceLockedError(ScopeError):
    """403 - the credential is fine; this WORKSPACE restricts who may edit it.

    THE DISTINCTION IS THE WHOLE POINT, and it is about the outbox rather than
    about the message. Every other 403 means the credential is wrong, so the
    drainer parks the queue and keeps the data -- re-sending with the same token
    would only fail again. This one means one DESTINATION is closed to this
    person: the credential is good, every other queued op is unaffected, and
    parking on it would stall a researcher's entire upload backlog behind one
    file bound for a workspace they are not on.

    So `classify` calls it permanent (dead-letter this op, keep draining) the
    same way `UnroutableEndpointError` is, and for the same reason: an op that
    can never move must not stop the ones that can. `probe outbox status` shows
    it; `probe outbox retry` re-queues it once access is granted.

    A ScopeError subclass so every `except ScopeError` still catches it.
    """

    @property
    def workspace_name(self) -> str | None:
        return (self.detail or {}).get("workspace_name") if isinstance(self.detail, dict) else None


class UploadRefused(RosError):
    """401/403 from a presigned upload URL: the upload's own signed capability
    was refused, never this machine's credential.

    A presigned PUT carries no Authorization header -- the URL, or its
    capability header, is the authorization -- so its refusal says nothing
    about the login: the capability expired, or it was minted by a server
    other than the one that answered. The second is #2073: a self-host install
    whose `public_base_url` still named Probe's hosted API handed out upload
    URLs there, and reading each refusal as a refused credential paused every
    write of the run. The outbox classifies this permanent: THIS upload fails
    and is recorded as failed; the queue goes on.

    Deliberately NOT an AuthError or ScopeError subclass: every
    `except AuthError` means "the credential is wrong", and this is not that.
    """


class NotFoundError(RosError):
    """404 - absent, other-tenant, or already deleted."""


class ProjectNotFound(NotFoundError):
    """No project by the ref a run's create named (absent, another team's, or hidden by a workspace limit). A
    `probe.init()` that meets it stops before training (`sdk/guard/DESIGN.md`, "project not found")."""


#: The one shape a refusal reason may take (`RosError.reason`): the server's `X-Probe-Refusal`
#: header and a dead letter's cause both keep only this, so no free text reaches telemetry.
_REFUSAL_CODE = re.compile(r"[a-z0-9_]{1,48}")


def is_refusal_code(value: object) -> bool:
    """Whether ``value`` is a refusal reason's shape: one short lowercase code."""
    return isinstance(value, str) and _REFUSAL_CODE.fullmatch(value) is not None


#: `ForeignRunWrite.reason`: a dead letter's cause when this client refused it itself.
FOREIGN_RUN_WRITE = "foreign_run_write"

#: The server's `Idempotency-Key` answers (`app/core/http/idempotency.py` `IdempotencyCode`): a request
#: under this key still runs (409, retry later), or this key already stored another request (422).
IDEMPOTENCY_IN_PROGRESS = "idempotency_in_progress"
IDEMPOTENCY_KEY_REUSED = "idempotency_key_reused"
#: A queued write past the server's key life (T9.1, D2): set aside, never resent blind.
KEY_EXPIRED = "key_expired"
KEY_NOT_KEPT = "key_not_kept"


def get_idempotency_code(exc: BaseException) -> str | None:
    """The `Idempotency-Key` layer's code on a refusal, or None: the body's `detail.code`, else the
    `X-Probe-Refusal` header (`reason`). The one place a client tells either answer apart."""
    detail = getattr(exc, "detail", None)
    for code in (detail.get("code") if isinstance(detail, dict) else None, getattr(exc, "reason", None)):
        if code in (IDEMPOTENCY_IN_PROGRESS, IDEMPOTENCY_KEY_REUSED):
            return code
    return None


class ForeignRunWrite(NotFoundError):
    """A write for another run, refused before it was queued or sent: a per-run token
    (`probe_run_`) may write only its own run, and the server answers any other run with 404
    ("a run token sees only its own run"). A 404 here too, so every caller handles it as it
    handled that answer, with no network call. Names both runs, never the token."""

    reason = FOREIGN_RUN_WRITE

    def __init__(self, own_run: str, target_run: str, *, route: str | None = None):
        super().__init__(
            f"refused a write for run {target_run}: this process's run token writes only run {own_run}",
            status=404,
            detail=FOREIGN_RUN_WRITE,
        )
        self.own_run, self.target_run = own_run, target_run
        self.route = route


#: The run resolver's 404 detail (`app/runs/service.py` `_NOT_FOUND`): the run a
#: write named does not exist for the credential that sent it. A run token's
#: refusal, a swept multipart upload, R2 and an absent route also answer 404,
#: with other details, and their writes are lost for reasons of ours.
#: tests/unit/external/analytics/test_delivery_alert_config.py pins it to the server's.
RUN_NOT_FOUND_DETAIL = "run not found"


#: `detail.code` on the server's 409 for a write a newer attempt superseded: its
#: write epoch is older than the run's (`app/telemetry/fencing.py`; the log-chunk
#: door's since 0270).
STALE_WRITE_EPOCH = "stale_write_epoch"
#: That refusal's message, the same from every server since 0185, which is how
#: one that sends no code is told apart.
_STALE_EPOCH_MESSAGE = re.compile(r"write carries epoch (\d+) but run \S+ is on epoch (\d+)")


def names_stale_write_epoch(exc: BaseException) -> bool:
    """The server refused the write because a newer attempt owns the run: the
    write's epoch is past, and no retry will ever land it. Told by
    `STALE_WRITE_EPOCH`, or on a server that sends no code by the epochs its
    message names (the carried one older than the run's); any other 409 is not."""
    if not isinstance(exc, ConflictError):
        return False
    detail = exc.detail if isinstance(exc.detail, dict) else {}
    if detail.get("code") == STALE_WRITE_EPOCH:
        return True
    # From the start of the message, so one that only quotes the phrase (a name
    # a person chose, echoed in another conflict) is never read as this refusal.
    match = _STALE_EPOCH_MESSAGE.match(str(exc))
    return match is not None and int(match.group(1)) < int(match.group(2))


def names_no_such_run(exc: BaseException) -> bool:
    """The server said the run does not exist -- not a workspace limit hiding
    it, not any other 404."""
    return (
        isinstance(exc, NotFoundError)
        and exc.detail == RUN_NOT_FOUND_DETAIL
        and not exc.workspace_limit_applied
    )


def is_route_absent(exc: BaseException) -> bool:
    """FastAPI's own 404 for a path no route matches: an older server. Any other 404 names what is missing."""
    return isinstance(exc, NotFoundError) and exc.detail == "Not Found"


def names_invalid_request(exc: BaseException) -> bool:
    """The server refused the values the request carried, field by field (FastAPI's 422 list,
    e.g. an artifact name with a leading '/'): what the caller sent, not a write we lost. A
    422 this client raises itself (staged bytes gone) has no server answer, so never matches."""
    detail = getattr(exc, "detail", None)
    return (
        isinstance(exc, ValidationError)
        and exc.status == 422
        and exc.server_message is not None
        and isinstance(detail, list)
        and bool(detail)
        and all(isinstance(item, dict) and "loc" in item for item in detail)
    )


def is_trash_refusal(exc: BaseException) -> bool:
    """The server's 410 TRASH notice: the write's run, group, experiment or project was put in
    the trash (by the caller) before the write arrived. Not a write we lost; a retired route's
    410 (`client_too_old`) carries no trash notice, so never matches."""
    return getattr(exc, "status", None) == 410 and bool(getattr(exc, "in_trash", False))


class ConflictError(RosError):
    """409 - natural-key conflict, or a delete blocked because a published
    experiment version pins something in the subtree. The detail is an object;
    the useful fields are surfaced as attributes."""

    def __init__(self, message: str, *, detail: Any = None):
        super().__init__(message, status=409, detail=detail)
        self.existing_id: str | None = None
        self.suggestion: str | None = None
        self.deleted: bool = False
        #: The slug's holder, on a create the slug namespace refused:
        #: ``{id, parent_project_id, kind, workspace_id}``. Slugs are one
        #: tenant-wide namespace for projects and experiments, so a create-or-get
        #: adopts the holder only when it is the thing it meant to create.
        self.existing: dict | None = None
        if isinstance(detail, dict):
            self.existing_id = detail.get("existing_id")
            self.suggestion = detail.get("suggestion")
            self.deleted = bool(detail.get("deleted", False))
            existing = detail.get("existing")
            self.existing = existing if isinstance(existing, dict) else None


class RunSlugTaken(ConflictError):
    """409 on a run create that sent its slug under `refuse` (D29): the slug is taken, ``suggestion`` names
    the free `<slug>-N`. Raised only by the run-create POST, so a project create-or-get 409 of the same
    shape (a holder hidden from the caller) is never read as one."""

    @classmethod
    def from_conflict(cls, conflict: ConflictError) -> "RunSlugTaken":
        """The same refusal, with every attribute the transport set on it."""
        taken = cls(str(conflict), detail=conflict.detail)
        taken.__dict__.update(vars(conflict))
        return taken


class LimitReachedError(RosError):
    """402 - the create was refused by a plan cap.

    A REFUSAL, not a failure: the request was valid, the credential was fine, and
    the same call will succeed once the tenant is on a paid plan or frees budget
    by deleting something. Retrying unchanged never helps, which is why this is
    its own class rather than a generic 4xx -- a caller with a retry loop needs to
    be able to tell it apart from the transient statuses without matching on a
    message.

    The detail object is contract surface (``CONTRACT.md``); the useful fields
    are surfaced as attributes, as with ``ConflictError``.
    """

    def __init__(self, message: str, *, detail: Any = None):
        super().__init__(message, status=402, detail=detail)
        self.limit: str | None = None
        self.current: int | None = None
        self.maximum: int | None = None
        self.plan: str | None = None
        #: Absent when the deployment configures no booking URL (self-host).
        self.booking_url: str | None = None
        #: The run a ref named, on a `history_locked` refusal of a `/v1/runs/{ref}` read; absent on an older server.
        self.run_id: str | None = None
        if isinstance(detail, dict):
            self.limit = detail.get("limit")
            self.current = detail.get("current")
            self.maximum = detail.get("maximum")
            self.plan = detail.get("plan")
            self.booking_url = detail.get("booking_url")
            run_id = detail.get("run_id")
            self.run_id = run_id if isinstance(run_id, str) and run_id else None


#: The `limit` of a refusal for a run older than the team's retention window: its detail is locked, never its writes.
HISTORY_LOCKED = "history_locked"


def get_locked_run_id(exc: BaseException) -> str | None:
    """The id of the run a ref named, when its read was refused only because the run is past the retention
    window (writes to it are never locked), else None: a petname write to an old run lands on this id."""
    if isinstance(exc, LimitReachedError) and exc.limit == HISTORY_LOCKED:
        return exc.run_id
    return None


#: The server marks a refusal that a newer client would not have received with
#: this in the body's top-level `code` (a retired route's 410), beside
#: `min_version`. Keyed on the CODE and never the status: the trash answers 410
#: too, and "upgrade" is the wrong thing to tell someone whose run is in it.
CLIENT_TOO_OLD = "client_too_old"


#: What a person types to get past a `client_too_old` refusal. The server's
#: sentence names it (`app/client_version`); a refusal that does not -- an older
#: server's, or a proxy's rewrite -- gets it appended, because "too old" without
#: the command is a dead end on a training box nobody is watching.
UPGRADE_COMMAND = "pip install -U probe-research"


def upgrade_message(message: str, min_version: str | None) -> str:
    """The refusal's sentence, ending in how to upgrade (added only when missing): the SDK's
    `render_server_message` line for `Action.UPDATE`, on the same line."""
    messages = _import_server_messages()
    refusal = messages.ServerMessage(text=message, action=messages.Action.UPDATE, min_version=min_version)
    return messages.render_server_message(refusal).replace("\n", " ")


class ProbeCannotRecord(RosError):
    """`probe.init()` found nowhere to keep the run: Probe refused or could not be reached, and the offline queue
    could not be written either (disk full, home not writable). The one setup failure with nothing to fall back to,
    so it stops the job before training starts (`sdk/guard/DESIGN.md`)."""


class ClientTooOldError(RosError):
    """The server retired what this client asked for; a newer release speaks it.

    Raised as-is where the caller is waiting (``probe.init()``, a CLI command).
    In the outbox it is permanent: the op dead-letters instead of retrying,
    because resending the same request from the same client can never succeed.
    ``min_version`` is the release that fixes it, when the server named one.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        detail: Any = None,
        min_version: str | None = None,
    ):
        super().__init__(message, status=status, detail=detail)
        self.min_version = min_version


class DocumentNotWritten(RosError):
    """An experiment was created or edited, and the document written after it was not.

    The experiment API takes no `document` yet, so a create (or an edit) with one
    is two writes: the first landed, the second failed. Raised so the caller
    knows the experiment EXISTS -- retrying the create would only meet its own
    slug -- and how to finish: the message names the command. ``experiment`` is
    the row the first write answered; ``__cause__`` is the failure."""

    def __init__(self, message: str, *, experiment: dict, status: int | None = None):
        super().__init__(message, status=status)
        self.experiment = experiment


class ValidationError(RosError):
    """422 - request validation (missing question, caps, malformed cursor, ...)."""

    #: Set by the transport when a many-run metrics read was refused for one run with too many series
    #: (`X-Series-Limit-Run`): that run's id, so the others can be read without it.
    series_limit_run: str | None = None


class UnsendableName(ValidationError):
    """An artifact name Probe refuses (its own 422 rule: an absolute path, a `..` segment, ...), refused here before
    anything is queued: every resend would be refused the same way (`journal.artifact_names`)."""

    def __init__(self, name: str, problem: str):
        super().__init__(f"artifact {problem} ({name[:200]!r}); nothing was queued", status=422)
        self.name, self.problem = name, problem  # `problem`: `reason` is the refusal code every RosError carries

    def __reduce__(self):
        # Rebuilt from its own arguments (`args` holds only the message); `__dict__` keeps status and the stop mark.
        return (type(self), (self.name, self.problem), self.__dict__)


class NearMissSlug(ValidationError):
    """A new project or experiment slug refused, not created: it looks like a typo of ``near`` (`_refuse_near_miss`).
    ``kind`` "project" stops `probe.init()` as a missing project (`sdk/guard/DESIGN.md`, "project not found")."""

    def __init__(self, message: str, kind: str, near: list[str]):
        super().__init__(message)
        self.kind, self.near = kind, near

    def __reduce__(self):
        # Rebuilt from its own arguments (`args` holds only the message); `__dict__` keeps status and the stop mark.
        return (type(self), (str(self), self.kind, self.near), self.__dict__)


class BadArgument(ValidationError):
    """A Probe call's argument Probe cannot use, refused before anything was sent. ``argument`` names it, so a guarded
    write drops it with one warning and goes on (`sdk/guard/DESIGN.md`); `PROBE_STRICT=1` and the CLI raise it."""

    def __init__(self, message: str, *, argument: str, detail: Any = None):
        super().__init__(message, detail=detail)
        self.argument = argument


class PlainRefusal(ValueError):
    """A value Probe refuses at the call, before anything is queued, its message one plain sentence (the value and the
    rule it breaks). A guarded call's warning says it as it is, never wrapped as `(ValueError: ...)` (G18)."""


class CannotJoinRun(ValidationError):
    """`PROBE_RUN_ID` names a run this machine cannot join (Probe has no such run for this key, or no offline queue
    for it is here). `probe.init()` opens a new run instead, with a warning (`sdk/guard/DESIGN.md`); `PROBE_STRICT=1`
    and the CLI raise it. ``can_open_another`` False: the credential is a per-run token, which records one run only,
    so no other run is opened (and nothing is written to the token's run in place of the one named)."""

    def __init__(self, message: str, *, can_open_another: bool = True):
        super().__init__(message)
        self.can_open_another = can_open_another


class MissingJobToken(ValidationError):
    """`probe.job_env()` has no Probe token to give the job, and its caller did not say the job brings its own
    (``has_own_token=True``): raised before anything is looked up, created or submitted."""


class CannotAttachByArgument(ValidationError):
    """`probe.init()` or `client.run()` was asked to attach to an existing run (`run_id=`, `id=`, `resume=`, ...) where
    it would create a new one, refused before anything was sent: its records would land in a run nobody meant, so it
    stops the job before training starts (`sdk/guard/DESIGN.md`)."""


class TeamFilesReadOnly(RosError):
    """A new file, version or move into the workspace or Shared (outside team datasets), refused here before
    anything is sent or queued: the server's files freeze (C6) refuses every one (`anchors.refuse_team_file_write`)."""


class KeyExpired(ValidationError):
    """A queued write whose first send may have landed longer ago than the server keeps its key:
    resent now, it could be written twice. Dead-lettered with its body (`reason` key_expired);
    never retried by itself, only by `probe outbox retry`."""

    reason = KEY_EXPIRED


class KeyNotKept(KeyExpired):
    """`KeyExpired`'s twin for a server that does not declare it keys the route (an older server, a rollback)."""

    reason = KEY_NOT_KEPT


#: The server marks "this team has several workspaces and the create named
#: none" with this in a 422's `detail.code` (2026-10-14, per-computer workspaces).
WORKSPACE_REQUIRED = "workspace_required"

#: How the server's 422 detail (a plain string) starts when a create names a workspace
#: that is gone: deleted, or another team's (twin: app/projects/workspaces/workspaces.py).
WORKSPACE_NOT_FOUND = "workspace_id not found"


class WorkspaceRequired(ValidationError):
    """422 - a new project needs a workspace and this computer has none set.

    Raised before anything is created, once the client could not fall back to
    your home workspace (none, or `probe workspace use --clear`): a team with
    several workspaces never has one guessed for it (the old guess, its oldest,
    filed every member's work under its first member). Fix: `probe workspace use
    <slug>` (this computer), `PROBE_WORKSPACE`, or `workspace=` / `--workspace`.
    """


class ProjectRequired(ValidationError):
    """A run was opened with no project or experiment, and none came from where it may look.

    Raised before any request: every run has a home. A run naming no project reads
    `PROBE_PROJECT`, the session's project (the daemon's) or `probe project use <slug>`; fix:
    set `PROBE_PROJECT`, or pass `project=` (`--project`). Its message names the fix that fits
    (`runs.home.MISSING_HOME_FIXES`): a script run by hand, a session the daemon does not record,
    a daemon that is not running, or one that did not pick in time.
    """

    def __init__(self, message: str = "", **kw: Any):
        super().__init__(message or PROJECT_REQUIRED_FIX, **kw)


#: What a run with no home is told (`ProjectRequired`): every way to name one.
PROJECT_REQUIRED_FIX = (
    "A run needs a project. Set PROBE_PROJECT=<slug>, or pass project=\"<slug>\" (CLI: --project); "
    "a new slug creates the project. Naming none uses PROBE_PROJECT, this session's project (where "
    "the Probe daemon records the session, waiting for it to set one) or `probe project use <slug>`."
)


def build_unfiled_parent_error(run_ref: object) -> ProjectRequired:
    """A child or fork inherits its parent's home; an unfiled parent (an older CLI made it) has none."""
    return ProjectRequired(
        f"run {run_ref} has no project, so a run descended from it has none to inherit. "
        f"Move the parent first: `probe run move {run_ref} --to <project>`."
    )


#: The server marks a refused workspace limit (`X-Probe-Workspace-Limit`) with these
#: in `detail.code`: a value that is not a uuid (400) or a uuid naming no workspace
#: the caller can see (422). `probe.sdk.settings.workspace_limit` raises them locally too.
INVALID_WORKSPACE_LIMIT = "invalid_workspace_limit"
WORKSPACE_LIMIT_UNKNOWN = "workspace_limit_unknown"
#: What every such refusal ends with: the limit is this computer's setting, so the
#: fix is a command on it, never a credential.
WORKSPACE_LIMIT_FIX = (
    "Run `probe workspace limit --team` or pick another (`probe workspace limit <workspace>`)."
)


class WorkspaceLimitError(ValidationError):
    """This computer's workspace limit was refused: no request it makes can succeed
    until the limit is changed. Not the credential and not the data -- the outbox
    keeps the write queued (`journal.classify`: transient) until it is fixed."""


class InvalidWorkspaceLimit(WorkspaceLimitError):
    """400 `invalid_workspace_limit`: the limit (or its team-items choice) is malformed."""


class WorkspaceLimitUnknown(WorkspaceLimitError):
    """422 `workspace_limit_unknown`: the limit names a workspace that no longer exists
    or that the caller cannot see."""


def _limit_message(detail: Any) -> str:
    message = _detail_message(detail)
    return message if "probe workspace limit" in message else f"{message.rstrip()} {WORKSPACE_LIMIT_FIX}"


class ServerError(RosError):
    """5xx - the API or a database is down / behind schema."""


class CapabilityUnavailable(RosError):
    """A client surface exists but the deployed backend lacks the capability."""

    def __init__(self, capability: str, message: str | None = None):
        self.capability = capability
        super().__init__(message or f"Probe capability is unavailable: {capability}")


_BY_STATUS: dict[int, type[RosError]] = {
    401: AuthError,
    403: ScopeError,
    404: NotFoundError,
    402: LimitReachedError,
    409: ConflictError,
    422: ValidationError,
}

#: Statuses whose class promotes fields off an object detail and therefore takes
#: ``(message, *, detail)`` instead of the base ``(message, *, status, detail)``.
_OBJECT_DETAIL_STATUSES = frozenset({402, 409})


def _detail_message(detail: Any) -> str:
    """`detail` as words: an object's message, a FastAPI 422 list as a sentence, never a repr."""
    return _import_server_messages().describe_detail(detail)


class ServerRefusedError(RosError):
    """The server refused with a code this client has no class for (a refusal newer than it).

    `str()` is the server's own sentence, and `server_message` carries its `code`, `message_id`
    and `action`: a caller shows it as given instead of a bare status."""


class RateLimitedError(ServerRefusedError):
    """429 `rate_limited`: a team API key read past its budget (600 a minute per API process). Reads already
    waited out `Retry-After` and tried again; ``retry_after`` says how long to wait before the next."""


#: The server's code on a team API key's 429 (app/accounts/auth/tokens/key_budget.py).
RATE_LIMITED = "rate_limited"


class TeamWriteSlowedError(ServerRefusedError):
    """429 `team_write_slowed`: the team holds over Probe's metric-data line, so its metric writes are slowed
    (app/runs/telemetry/team_usage). Transient: the outbox waits out `Retry-After` and sends it again."""


#: The server's code when it slows a team's metric writes (twin: app/runs/telemetry/team_usage/slowdown.py).
TEAM_WRITE_SLOWED = "team_write_slowed"


def error_for(status: int, detail: Any, server_message: ServerMessage | None = None) -> RosError:
    """Build the right exception for an HTTP status + parsed ``detail``, carrying what the server
    said (`server_message`; read from ``detail`` when the caller has no whole body)."""
    message = server_message or _import_server_messages().parse_server_message(status, {"detail": detail})
    error = _choose_error(status, detail, message)
    error.server_message = message
    return error


def _choose_error(status: int, detail: Any, message: ServerMessage) -> RosError:
    """`error_for`'s class choice."""
    # BEFORE the status table: a workspace-write refusal is a 403 whose meaning
    # is per-DESTINATION, not per-credential, and only `detail.code` separates
    # the two. Branching on the code rather than the status is what stops one
    # closed workspace from parking a whole outbox.
    if (
        status == 403
        and isinstance(detail, dict)
        and detail.get("code") == WORKSPACE_WRITE_DENIED
    ):
        return WorkspaceLockedError(_detail_message(detail), status=403, detail=detail)
    if status == 422 and isinstance(detail, dict) and detail.get("code") == WORKSPACE_REQUIRED:
        return WorkspaceRequired(_detail_message(detail), status=422, detail=detail)
    if isinstance(detail, dict) and detail.get("code") == WORKSPACE_LIMIT_UNKNOWN:
        return WorkspaceLimitUnknown(_limit_message(detail), status=status, detail=detail)
    if isinstance(detail, dict) and detail.get("code") == INVALID_WORKSPACE_LIMIT:
        return InvalidWorkspaceLimit(_limit_message(detail), status=status, detail=detail)
    if status == 429 and isinstance(detail, dict) and detail.get("code") == RATE_LIMITED:
        return RateLimitedError(message.text or _detail_message(detail), status=status, detail=detail)
    if status == 429 and isinstance(detail, dict) and detail.get("code") == TEAM_WRITE_SLOWED:
        return TeamWriteSlowedError(message.text or _detail_message(detail), status=status, detail=detail)
    if status in _OBJECT_DETAIL_STATUSES:
        cls = _BY_STATUS[status]
        return cls(_detail_message(detail), detail=detail)  # type: ignore[call-arg]
    cls = _BY_STATUS.get(status)
    if cls is None and status < 500 and (message.code or message.message_id):
        return ServerRefusedError(message.text or _detail_message(detail), status=status, detail=detail)
    if cls is None:
        cls = ServerError if status >= 500 else RosError
    return cls(_detail_message(detail), status=status, detail=detail)


class UnfilteredListing(RosError):
    """A ``?slug=`` lookup came back unfiltered, so a MISS proves nothing.

    FastAPI silently DROPS a query parameter a route does not declare, so an
    engine predating the filter answers an unfiltered first page. ``_exactly``
    degrades that to "absent", which is right for get-or-create and wrong for
    anything deciding whether a UUID-shaped ref is an id: there, "not a slug" is
    the premise the whole decision rests on.

    Detected by row count -- the one signal that survives the drop, since an
    exact match on a UNIQUE column returns 0 or 1.
    """

