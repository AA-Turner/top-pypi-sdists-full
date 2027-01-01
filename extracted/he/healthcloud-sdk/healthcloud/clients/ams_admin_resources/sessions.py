"""Typed governed authoring sessions and messages on the VibeCoder routes."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Literal

from ...models.ams_tuning import TuningAttachment, TuningMessage, TuningPlan, TuningPlanPage, TuningSession

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

_MODE = {"plan", "implement"}
_PLAN_OPERATION = {"modify", "create"}
_AGENT_TYPE = {"Application", "Utility"}
PROMPT_MAX_CHARS = 20000

_HEX64 = re.compile(r"[0-9a-fA-F]{64}")
# The server's own multipart cap (5 MiB, streamed in 1 MB chunks) and the
# extension allow-list it applies on the agent-backed path. A draft session
# accepts any extension, so this is the intersection both paths accept.
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
SUPPORTED_ATTACHMENT_EXTENSIONS = ("txt", "md", "pdf", "docx")
DEFAULT_ATTACHMENT_CONTENT_TYPE = "application/octet-stream"


def _session_id(value: str) -> str:
    from ..ams_admin import _path_id

    return _path_id(value, "session_id")


def _mode(value: object) -> str:
    if value not in _MODE:
        raise ValueError("mode must be 'plan' or 'implement'")
    return str(value)


def _limit(value: object, name: str, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise ValueError(f"{name} must be an integer between 1 and {maximum}")
    return value


def _attachment_id(value: str) -> str:
    from ..ams_admin import _path_id

    return _path_id(value, "attachment_id")


def _filename(value: object) -> str:
    """The bare file name to send: the server also strips directories, but a
    client that sends ``../../x.txt`` is asking for the wrong file."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError("filename is required")
    name = value.replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not name or name in {".", ".."}:
        raise ValueError("filename is required")
    return name


def _content(value: object) -> bytes:
    if not isinstance(value, (bytes, bytearray, memoryview)):
        raise ValueError("content must be bytes")
    content = bytes(value)
    if len(content) > MAX_ATTACHMENT_BYTES:
        raise ValueError("content must be at most 5 MiB")
    return content


def _plan_id(value: str) -> str:
    from ..ams_admin import _path_id

    return _path_id(value, "plan_id")


def _config_version(value: object) -> int:
    """The apply/rollback version guard the tuning methods already use."""

    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("expected_config_version must be an integer >= 1")
    return value


def _plan_hash(value: object) -> str:
    """A plan hash is 64 hex characters, checked locally like every other input.

    The length alone let a 64-character non-hex string through to the server,
    where every other bound in this module is enforced before the request.
    """

    if not isinstance(value, str) or _HEX64.fullmatch(value) is None:
        raise ValueError("plan_hash must be exactly 64 hexadecimal characters")
    return value


def _confirm(value: object) -> bool:
    if not isinstance(value, bool):
        raise ValueError("confirm must be a boolean")
    return value


def _rollback_reason(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("reason must be a string")
    if len(value) > 2000:
        raise ValueError("reason must be at most 2000 characters")
    return value


def _plan_operation(value: object) -> str:
    if value not in _PLAN_OPERATION:
        raise ValueError("operation must be 'modify' or 'create'")
    return str(value)


def _agent_type(value: object) -> str:
    if value not in _AGENT_TYPE:
        raise ValueError("agent_type must be 'Application' or 'Utility'")
    return str(value)


def _plan_prompt(value: object) -> str:
    """Protected free text, at most 20000 characters.

    An empty string is allowed on purpose: whether a prompt is required is the
    server's rule (a create plan refuses a blank prompt with its own 422), so
    the client does not invent a second one.
    """

    if not isinstance(value, str):
        raise ValueError("prompt must be a string")
    if len(value) > PROMPT_MAX_CHARS:
        raise ValueError(f"prompt must be at most {PROMPT_MAX_CHARS} characters")
    return value


def _text(
    value: object,
    name: str,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> str:
    """Mirror the published contract's own string bounds, and nothing tighter.

    ``agent_id`` and ``initial_prompt`` declare no minimum length and
    ``idempotency_key`` declares only a maximum, so a blank value is the
    server's to refuse, not the client's: refusing it locally would reject a
    contract-legal call. ``content`` is the one field with ``minLength: 1``.
    """

    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    if minimum is not None and len(value) < minimum:
        raise ValueError(f"{name} must be at least {minimum} characters")
    if maximum is not None and len(value) > maximum:
        raise ValueError(f"{name} must be at most {maximum} characters")
    return value


def _required(value: object, what: str) -> object:
    """These routes require a body; the shared model decoder checks its shape."""

    if value is None:
        article = "an" if what == "attachment" else "a"
        raise ValueError(f"expected {article} {what} object")
    return value


class MessagesResource:
    """The messages of one governed authoring session (``/vibecoder/sessions/{id}/messages``)."""

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self, session_id: str, *, limit: int | None = None) -> list[TuningMessage]:
        """List a session's messages (``GET``, server default 100, clamped to 200).

        The server returns the most recent messages oldest-first. A non-owned,
        expired or missing session answers 404.
        """
        session_id = _session_id(session_id)
        params = None if limit is None else {"limit": _limit(limit, "limit", 200)}
        value = self._client.get(f"/vibecoder/sessions/{session_id}/messages", params=params)
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of message objects")
        return [self._client.model(TuningMessage, item) for item in value]

    def add(
        self,
        session_id: str,
        *,
        content: str,
        mode: Literal["plan", "implement"] = "plan",
        idempotency_key: str | None = None,
    ) -> TuningMessage:
        """Append one user message (``POST``, 201).

        ``content`` is protected free text (1..20000 characters): it is sent
        once and never logged. The server refuses ``implement`` mode with 501
        and a mode that differs from the session's with 409. When
        ``idempotency_key`` matches an earlier message the server answers 201
        with that existing message instead of inserting a second one.
        """
        session_id = _session_id(session_id)
        body: dict = {
            "content": _text(content, "content", minimum=1, maximum=20000),
            "mode": _mode(mode),
        }
        if idempotency_key is not None:
            body["idempotency_key"] = _text(idempotency_key, "idempotency_key", maximum=128)
        value = self._client.post(f"/vibecoder/sessions/{session_id}/messages", json=body)
        return self._client.model(TuningMessage, _required(value, "message"))


class AttachmentsResource:
    """Files attached to one governed authoring session (``/vibecoder/sessions/{id}/attachments``).

    An agent-backed session stores the file as an agent attachment and links it
    to the session; a session with no ``agent_id`` stores a draft attachment.
    Both paths answer the same routes with different object shapes, so reads
    decode into :class:`~healthcloud.models.ams_tuning.TuningAttachment`, which
    covers both. ``storage_key``/``content_hash`` are part of that model and are
    never part of a safe display projection.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def upload(
        self,
        session_id: str,
        *,
        filename: str,
        content: bytes,
        content_type: str | None = None,
    ) -> TuningAttachment:
        """Upload one file to a session (``POST``, multipart field ``file``, 201).

        ``content`` is protected file content: it is sent once and never logged,
        cached or echoed. Only the bare ``filename`` is sent; the server applies
        its own safe-filename rules and, on the agent-backed path, derives the
        content type from the extension. The server refuses a file over 5 MiB
        with 413 (route stream cap) or 422 (service size check), an unsafe or
        blank filename with 422, an extension outside ``txt``/``md``/``pdf``/
        ``docx`` with 422 on the agent path, and a missing, expired or another
        user's session with 404.
        """
        session_id = _session_id(session_id)
        files = {
            "file": (
                _filename(filename),
                _content(content),
                content_type or DEFAULT_ATTACHMENT_CONTENT_TYPE,
            )
        }
        value = self._client.post(f"/vibecoder/sessions/{session_id}/attachments", files=files)
        return self._client.model(TuningAttachment, _required(value, "attachment"))

    def list(self, session_id: str) -> list[TuningAttachment]:
        """List one session's attachments (``GET``).

        Agent-backed sessions return the agent attachments linked to this
        session; a session with no ``agent_id`` returns its draft attachments.
        The server gives no ordering guarantee. A missing, expired or another
        user's session answers 404.
        """
        session_id = _session_id(session_id)
        value = self._client.get(f"/vibecoder/sessions/{session_id}/attachments")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of attachment objects")
        return [self._client.model(TuningAttachment, item) for item in value]

    def delete(self, session_id: str, attachment_id: str) -> None:
        """Remove one attachment from a session (``DELETE``, 204, no body).

        These are two different server effects under one route: on an
        agent-backed session the file is *detached* from the session and the
        agent attachment (and its stored object) survives; on a session with no
        ``agent_id`` the draft attachment row is deleted. A missing session, or
        an attachment not linked to it, answers 404.
        """
        session_id = _session_id(session_id)
        self._client.delete(f"/vibecoder/sessions/{session_id}/attachments/{_attachment_id(attachment_id)}")


class PlansResource:
    """Exact proposed create/configure plans for one authoring session.

    Review, apply once and roll back: this resource generates a plan, reloads
    it, applies it exactly once against its own hash and version, and rolls one
    applied plan back. There is no approval receipt, no retry, no replay and no
    direct ``PUT /agents/{id}`` fallback anywhere here.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(
        self,
        session_id: str,
        *,
        limit: int | None = None,
        before_plan_id: str | None = None,
        idempotency_key: str | None = None,
    ) -> TuningPlanPage:
        """Discover owned stored plans with one GET; never replay generation.

        Follow next_before_plan_id explicitly for older results. An empty page
        does not prove an uncertain request failed or is safe to resend.
        """
        session_id = _session_id(session_id)
        params = {}
        if limit is not None:
            params["limit"] = _limit(limit, "limit", 100)
        if before_plan_id is not None:
            if not isinstance(before_plan_id, str) or not before_plan_id.strip():
                raise ValueError("before_plan_id must be non-blank")
            params["before_plan_id"] = _text(before_plan_id, "before_plan_id", maximum=128)
        if idempotency_key is not None:
            if not isinstance(idempotency_key, str) or not idempotency_key.strip():
                raise ValueError("idempotency_key must be non-blank")
            params["idempotency_key"] = _text(idempotency_key, "idempotency_key", maximum=128)
        value = self._client.get(f"/vibecoder/sessions/{session_id}/plans", params=params)
        return self._client.model(TuningPlanPage, _required(value, "plan discovery page"))

    def generate(
        self,
        session_id: str,
        *,
        operation: Literal["modify", "create"] = "modify",
        prompt: str | None = None,
        agent_type: Literal["Application", "Utility"] | None = None,
        idempotency_key: str | None = None,
    ) -> TuningPlan:
        """Generate one plan (``POST /vibecoder/sessions/{id}/plan``, 201).

        The server calls the planner once; there is no second model call. When
        ``prompt`` is omitted the server falls back to the session's initial
        prompt or its last message, so a creation plan with neither answers
        422 ``"a prompt is required for agent creation"``. ``prompt`` is
        protected free text: it is sent once and never logged. ``agent_type``
        applies to a creation plan only. A missing, expired or another user's
        session answers 404; an unavailable planner answers 503.
        """
        session_id = _session_id(session_id)
        operation = _plan_operation(operation)
        body: dict = {"operation": operation}
        if prompt is not None:
            body["prompt"] = _plan_prompt(prompt)
        if agent_type is not None:
            if operation != "create":
                raise ValueError("agent_type applies to a create plan only")
            body["agent_type"] = _agent_type(agent_type)
        if idempotency_key is not None:
            body["idempotency_key"] = _text(idempotency_key, "idempotency_key", maximum=128)
        value = self._client.post(f"/vibecoder/sessions/{session_id}/plan", json=body)
        return self._client.model(TuningPlan, _required(value, "plan"))

    def get(self, plan_id: str) -> TuningPlan:
        """Reload one plan (``GET /vibecoder/plans/{id}``).

        The plan is immutable: a reload after the session gained messages or
        attachments returns the same ``plan_hash`` and diff. A missing,
        expired or another user's plan answers 404.
        """
        value = self._client.get(f"/vibecoder/plans/{_plan_id(plan_id)}")
        return self._client.model(TuningPlan, _required(value, "plan"))

    def apply(
        self,
        plan_id: str,
        *,
        plan_hash: str,
        expected_config_version: int,
        confirm: bool,
    ) -> TuningPlan:
        """Apply one reviewed plan (``POST /vibecoder/plans/{id}/apply``, 200).

        The request is sent exactly once and binds the reviewed content: the
        server refuses 409 when ``plan_hash`` no longer matches, when the plan
        is no longer ``proposed`` (``already_applied``/``plan_not_applicable``),
        when the session's attachments moved (``attachments_changed``) or when
        the agent's configuration moved (``stale_baseline``/``concurrent_edit``).

        A ``modify`` plan is version-checked: ``expected_config_version`` must
        be the plan's own ``base_config_version`` and the agent is updated in
        one version-checked transaction. A ``create`` plan takes no baseline,
        so the route schema still requires ``expected_config_version >= 1``
        while the creation branch never reads it: callers pass a documented
        protocol filler (``1``) rather than inventing a version check.

        The round trip makes no claim about publication, serving/runtime or
        attachment/file readback: the pinned contract exposes no readback for
        those, and the server reports publication as ``not_applicable``. A
        transport error or 5xx can occur after the mutation committed, so the
        caller must reload the plan and the agent before deciding anything.
        """
        plan_id = _plan_id(plan_id)
        body = {
            "plan_hash": _plan_hash(plan_hash),
            "expected_config_version": _config_version(expected_config_version),
            "confirm": _confirm(confirm),
        }
        value = self._client.post(f"/vibecoder/plans/{plan_id}/apply", json=body)
        return self._client.model(TuningPlan, _required(value, "plan"))

    def rollback(
        self,
        plan_id: str,
        *,
        expected_config_version: int,
        confirm: bool,
        reason: str = "",
    ) -> TuningPlan:
        """Roll one applied plan back (``POST /vibecoder/plans/{id}/rollback``, 200).

        Only a plan whose status is ``applied`` or ``publish_failed`` **and**
        which carries an ``agent_id`` is eligible (409 ``rollback_not_eligible``).
        The route restores only the fields that plan changed, not the whole
        recorded snapshot, and it is version-checked: a later edit answers 409
        ``concurrent_edit``. It does not delete an agent a creation plan made.
        ``reason`` is protected free text bounded to 2000 characters; it is
        sent once and never echoed. A transport error or 5xx can occur after
        the rollback committed, so the caller must reload before acting again.
        """
        plan_id = _plan_id(plan_id)
        body = {
            "expected_config_version": _config_version(expected_config_version),
            "confirm": _confirm(confirm),
            "reason": _rollback_reason(reason),
        }
        value = self._client.post(f"/vibecoder/plans/{plan_id}/rollback", json=body)
        return self._client.model(TuningPlan, _required(value, "plan"))


class SessionsResource:
    """Governed authoring sessions for the authenticated AMS user."""

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client
        self.attachments = AttachmentsResource(client)
        self.messages = MessagesResource(client)
        self.plans = PlansResource(client)

    def create(
        self,
        *,
        agent_id: str | None = None,
        mode: Literal["plan", "implement"] = "plan",
        initial_prompt: str | None = None,
    ) -> TuningSession:
        """Create one session (``POST /vibecoder/sessions``, 201).

        ``mode="implement"`` is refused by the server with 501. When
        ``agent_id`` is given the server checks that the agent belongs to the
        caller's tenant (404 otherwise). ``initial_prompt`` (protected free
        text, at most 20000 characters) becomes the session's first ``user``
        message in the same server transaction. No model is called.
        """
        body: dict = {"mode": _mode(mode)}
        if agent_id is not None:
            body["agent_id"] = _text(agent_id, "agent_id")
        if initial_prompt is not None:
            body["initial_prompt"] = _text(initial_prompt, "initial_prompt", maximum=20000)
        value = self._client.post("/vibecoder/sessions", json=body)
        return self._client.model(TuningSession, _required(value, "session"))

    def list(self, *, limit: int | None = None) -> list[TuningSession]:
        """List the caller's non-expired sessions (``GET``, default 50, max 100).

        The server returns them newest-first and scopes them to the
        authenticated user inside the session's tenant.
        """
        params = None if limit is None else {"limit": _limit(limit, "limit", 100)}
        value = self._client.get("/vibecoder/sessions", params=params)
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of session objects")
        return [self._client.model(TuningSession, item) for item in value]

    def get(self, session_id: str) -> TuningSession | None:
        """Read one session (``GET /vibecoder/sessions/{id}``).

        A missing, expired or other user's session answers 404. A ``200`` with
        a JSON null body is reported as ``None`` so the caller can treat it as
        "no such session" instead of an object with no fields.
        """
        value = self._client.get(f"/vibecoder/sessions/{_session_id(session_id)}")
        return self._client.model(TuningSession, value)
