"""Canonical Session callback mapping and events around a Host-owned port."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, assert_never
from uuid import NAMESPACE_URL, uuid5

from pydantic import (
    Field,
    JsonValue,
    TypeAdapter,
    ValidationError,
)

from ...app_server.session.models.callbacks import (
    BLANK_DENY_REASON_ERROR,
    AllowApproval,
    AnsweredCallbackOutcome,
    ApprovalCallback,
    AuthCallback,
    AuthRequest,
    CallbackKind,
    CallbackOutcome,
    CallbackResult,
    CancelledCallbackOutcome,
    ClientHookCallback,
    ClientToolCallback,
    DenyApproval,
    FailedCallbackOutcome,
    SessionCallback,
)
from ...app_server.session.models.common import ProtocolError
from ...app_server.session.models.events import (
    CallbackOpenedEvent,
    CallbackResolvedEvent,
)
from ...core import protocol as core_protocol
from ..capabilities.callbacks import (
    AcceptedCallback,
    ApprovalCallbackInvocation,
    ApprovalDecision,
    ApprovalDenial,
    CallbackInvocation,
    CallbackTool,
    CapabilityCallbackClosedError,
    CapabilityCallbackOpenRequest,
    CapabilityCallbackPort,
    CapabilityCallbackRequest,
    CapabilityCallbackResult,
    CapabilityCallbackTimedOutError,
    DescribedCallbackOpenRequest,
    SignInAnswer,
    SignInCallbackInvocation,
    hook_tool_id,
    read_sign_in_answer,
)
from ..capabilities.models import (
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    HookInvocationBase,
    PostAgentTurnHookInvocation,
    PostCompactionHookInvocation,
    PostLlmCallHookInvocation,
    PostToolCallHookInvocation,
    PreAgentTurnHookInvocation,
    PreLlmCallHookInvocation,
    PreToolCallHookContinue,
    PreToolCallHookInvocation,
    PreToolCallHookSkip,
    ProvidedToolInvocation,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
)
from ..content import to_core_content, to_model_json_text, tool_returned_error
from ..observability import (
    CallbackWaitFinished,
    ObservabilitySink,
    guarded_sink,
)
from ..tools.sandbox import OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS
from .events.publisher import SessionEventPublisher
from .events.state import SessionEventBatch

# Runtime callback id in, the identity a client answers on out.
type PublicCallbackIdMapper = Callable[[str], str]

_PUBLIC_CALLBACK_ID_NAMESPACE = uuid5(NAMESPACE_URL, "mistral-workflow-harness-capability-callback")

# Marks the batch ID of a callback's opening or resolution. A restored Runtime opens a
# still-pending callback again with the same batch ID, so a new process must fold it again.
CALLBACK_BATCH_MARKER = ":callback:"


def public_callback_id(runtime_callback_id: str) -> str:
    """The UUID a client answers a Runtime callback on.

    Runtime ids are not all UUIDs: a Hook callback is ``<action id>:<binding id>``. Every
    Host publishes this mapping, so one Runtime callback has one public id on all of them.
    """

    return str(uuid5(_PUBLIC_CALLBACK_ID_NAMESPACE, runtime_callback_id))


# A callback can close without an answer, and then nothing else on the session says why.
_TIMED_OUT_OUTCOME = FailedCallbackOutcome(
    error=ProtocolError(message="The callback deadline elapsed.", code="callback_timed_out")
)
_ABANDONED_OUTCOME = FailedCallbackOutcome(
    error=ProtocolError(
        message="The callback was closed before it was answered.", code="callback_abandoned"
    )
)
# A Host that closes a callback without saying why. The answer never arrived and the
# reason is not ours to invent, so the resolution says only that.
_CANCELLED_OUTCOME = CancelledCallbackOutcome()
# The applied approval answers, in the shape a client sends them.
_ALLOWED_ONCE_OUTCOME = AnsweredCallbackOutcome(output={"decision": "allow", "scope": "once"})
_ALLOWED_ONCE_OUTSIDE_SCOPE_OUTCOME = AnsweredCallbackOutcome(
    output={"decision": "allow", "scope": "once", "allowOutsideDefaultScope": True}
)
_ALLOWED_FOR_SESSION_OUTCOME = AnsweredCallbackOutcome(
    output={"decision": "allow", "scope": "session"}
)
_DENIED_OUTCOME = AnsweredCallbackOutcome(output={"decision": "deny"})
# What the model reads for a pre-tool-call Hook approval denied without a reason.
_HOOK_DENIAL = "permission denied"


def closed_without_answer(outcome: CallbackOutcome | None) -> bool:
    """Whether a callback resolution says it closed unanswered: timed out, abandoned or cancelled.

    A client answer that reports an error is still an answer.
    """
    return isinstance(outcome, CancelledCallbackOutcome) or outcome in (
        _TIMED_OUT_OUTCOME,
        _ABANDONED_OUTCOME,
    )


def _answer_outcome(
    result: CapabilityCallbackResult,
    *,
    allow_outside_default_scope: bool = False,
) -> CallbackOutcome:
    """Read the outcome off an answer that arrived.

    A client declining answers the callback, it does not fail it, so the refusal comes
    back as a normal result carrying a failure rather than as a raise.

    An approval outcome carries the applied answer. Only the first answer applies, so a
    client whose answer came second reads here which one counted.
    """
    answer = result.result
    if isinstance(answer, CapabilityInvocationFailed):
        return FailedCallbackOutcome(
            error=ProtocolError(
                message=answer.error.message,
                code=answer.error.code,
                details=answer.error.details,
            )
        )
    match answer:
        case ApprovalDecision.ALLOW_ONCE if allow_outside_default_scope:
            return _ALLOWED_ONCE_OUTSIDE_SCOPE_OUTCOME
        case ApprovalDecision.ALLOW_ONCE | PreToolCallHookContinue():
            return _ALLOWED_ONCE_OUTCOME
        case ApprovalDecision.ALLOW_SESSION:
            return _ALLOWED_FOR_SESSION_OUTCOME
        case ApprovalDenial(reason=reason):
            return AnsweredCallbackOutcome(output={"decision": "deny", "reason": reason})
        case ApprovalDecision.DENY | PreToolCallHookSkip():
            return _DENIED_OUTCOME
        case _:
            return AnsweredCallbackOutcome()


@dataclass(frozen=True, slots=True)
class ApprovalFileTarget:
    """Host-resolved file target attached to a local approval callback."""

    resolved_path: str
    outside_default_scope: bool


type ApprovalTargetResolver = Callable[[str, ApprovalCallbackInvocation], ApprovalFileTarget | None]


def callback_kind(invocation: CallbackInvocation) -> CallbackKind:
    """The kind of the public callback `build_session_callback` maps `invocation` to."""
    match invocation:
        case ApprovalCallbackInvocation() | PreToolCallHookInvocation():
            return "approval"
        case SignInCallbackInvocation():
            return "auth"
        case ProvidedToolInvocation():
            return "client_tool"
        case (
            PreAgentTurnHookInvocation()
            | PreLlmCallHookInvocation()
            | PostCompactionHookInvocation()
            | PostLlmCallHookInvocation()
            | PostAgentTurnHookInvocation()
            | PostToolCallHookInvocation()
        ):
            return "client_hook"
        case _:
            assert_never(invocation)


def _callback_call_id(invocation: CallbackInvocation) -> str | None:
    """The tool call a callback is about, as `build_session_callback` reports it."""
    match invocation:
        case ApprovalCallbackInvocation() | SignInCallbackInvocation():
            return invocation.tool_call_id
        case PreToolCallHookInvocation():
            return invocation.tool_call.call_id
        case ProvidedToolInvocation():
            return invocation.call_id
        case (
            PreAgentTurnHookInvocation()
            | PreLlmCallHookInvocation()
            | PostCompactionHookInvocation()
            | PostLlmCallHookInvocation()
            | PostAgentTurnHookInvocation()
            | PostToolCallHookInvocation()
        ):
            return None
        case _:
            assert_never(invocation)


class SessionEventCapabilityCallbackPort(CapabilityCallbackPort):
    """Publish the canonical callback lifecycle while delegating Host storage."""

    def __init__(
        self,
        delegate: CapabilityCallbackPort,
        *,
        session_id: str,
        event_publisher: SessionEventPublisher,
        time_unix_ms: Callable[[], int],
        public_callback_id: PublicCallbackIdMapper | None = None,
        resolve_approval_target: ApprovalTargetResolver | None = None,
        is_outside_default_scope_approval: Callable[[str], bool] | None = None,
        sink: ObservabilitySink | None = None,
    ) -> None:
        self._delegate = delegate
        self._session_id = session_id
        self._sink = guarded_sink(sink)
        self._event_publisher = event_publisher
        self._time_unix_ms = time_unix_ms
        # The identity a client answers on, when a Host mints its own. Must be a pure
        # function of the Runtime id: the opening and the resolution are published from
        # different call sites. Defaults to identity, for a Host answering in process.
        self._public_callback_id = public_callback_id or (lambda callback_id: callback_id)
        self._resolve_approval_target = resolve_approval_target
        self._is_outside_default_scope_approval = is_outside_default_scope_approval
        self._opened_callback_ids: set[str] = set()
        self._resolved_callback_ids: set[str] = set()
        self._callback_turns: dict[str, str] = {}
        self._openings: dict[str, asyncio.Task[CapabilityCallbackRequest]] = {}

    def get_request(self, callback_id: str) -> CapabilityCallbackRequest | None:
        return self._delegate.get_request(callback_id)

    async def open(
        self,
        request: CapabilityCallbackOpenRequest,
        *,
        timeout_ms: int,
    ) -> CapabilityCallbackRequest:
        """Open the callback and publish its opening.

        A stop of the caller does not cut the two apart: a callback the Host stored is
        published as opened, so its later resolution never comes alone. An open of a callback
        whose opening is still running, as from its Action started again, joins that opening.
        """
        opening = self._openings.get(request.callback_id)
        if opening is None:
            opening = asyncio.ensure_future(self._open(request, timeout_ms=timeout_ms))
            self._openings[request.callback_id] = opening
            opening.add_done_callback(lambda done: self._settle_opening(request.callback_id, done))
        # asyncio.wait does not pass the caller's cancellation into the opening. Python 3.14's
        # asyncio.shield logs a later failure of the opening once its only waiter is cancelled.
        await asyncio.wait({opening})
        return opening.result()

    async def _open(
        self,
        request: CapabilityCallbackOpenRequest,
        *,
        timeout_ms: int,
    ) -> CapabilityCallbackRequest:
        tool = None
        if isinstance(request, DescribedCallbackOpenRequest):
            tool = request.tool
            request = request.without_tool()
        opened = await self._delegate.open(request, timeout_ms=timeout_ms)
        self._callback_turns[opened.callback_id] = opened.invocation.turn_id
        if opened.callback_id not in self._opened_callback_ids:
            public_id = self._public_callback_id(opened.callback_id)
            approval_target = (
                self._resolve_approval_target(public_id, opened.invocation)
                if self._resolve_approval_target is not None
                and isinstance(opened.invocation, ApprovalCallbackInvocation)
                else None
            )
            await self._publish(
                f"{opened.callback_id}:opened",
                CallbackOpenedEvent(
                    callback=build_session_callback(
                        opened,
                        callback_id=public_id,
                        tool=tool,
                        approval_target=approval_target,
                    )
                ),
            )
            self._opened_callback_ids.add(opened.callback_id)
        return opened

    def _settle_opening(
        self, callback_id: str, opening: asyncio.Task[CapabilityCallbackRequest]
    ) -> None:
        del self._openings[callback_id]
        # Retrieve a failure whose waiter was cancelled, so asyncio does not log it.
        if not opening.cancelled():
            opening.exception()

    async def wait_for_result(
        self,
        callback_id: str,
        *,
        deadline_unix_ms: int,
    ) -> CapabilityCallbackResult:
        turn_id = self._turn_of(callback_id)
        try:
            result = await self._wait_reported(callback_id, deadline_unix_ms=deadline_unix_ms)
        except CapabilityCallbackTimedOutError:
            await self._close(callback_id, outcome=_TIMED_OUT_OUTCOME, turn_id=turn_id)
            raise
        except CapabilityCallbackClosedError:
            await self._close(callback_id, outcome=_ABANDONED_OUTCOME, turn_id=turn_id)
            raise
        allow_outside_default_scope = (
            self._is_outside_default_scope_approval(self._public_callback_id(callback_id))
            if self._is_outside_default_scope_approval is not None
            else False
        )
        await self._publish_resolved(
            callback_id,
            outcome=_answer_outcome(
                result, allow_outside_default_scope=allow_outside_default_scope
            ),
            turn_id=turn_id,
        )
        return result

    async def _wait_reported(
        self, callback_id: str, *, deadline_unix_ms: int
    ) -> CapabilityCallbackResult:
        # The wait ends when the delegate returns: closing the callback is the platform's time.
        started_at_unix_ms = self._time_unix_ms()
        try:
            return await self._delegate.wait_for_result(
                callback_id, deadline_unix_ms=deadline_unix_ms
            )
        finally:
            self._report_wait(callback_id, started_at_unix_ms)

    def _report_wait(self, callback_id: str, started_at_unix_ms: int) -> None:
        request = self._delegate.get_request(callback_id)
        if self._sink is None or request is None:
            return
        self._sink.emit(
            CallbackWaitFinished(
                turn_id=request.invocation.turn_id,
                callback_id=callback_id,
                kind=callback_kind(request.invocation),
                call_id=_callback_call_id(request.invocation),
                duration_seconds=max(self._time_unix_ms() - started_at_unix_ms, 0) / 1000,
            )
        )

    async def close(
        self, callback_id: str, *, outcome: CallbackOutcome = _CANCELLED_OUTCOME
    ) -> None:
        await self._close(callback_id, outcome=outcome, turn_id=self._turn_of(callback_id))

    def accepted_results(self, turn_id: str) -> list[AcceptedCallback]:
        return self._delegate.accepted_results(turn_id)

    def retain_turns(self, turn_ids: frozenset[str]) -> None:
        self._delegate.retain_turns(turn_ids)
        self._callback_turns = {
            callback_id: turn_id
            for callback_id, turn_id in self._callback_turns.items()
            if turn_id in turn_ids
        }
        self._opened_callback_ids.intersection_update(self._callback_turns)
        self._resolved_callback_ids.intersection_update(self._callback_turns)

    def _turn_of(self, callback_id: str) -> str | None:
        """The turn that opened the callback: a port rebuilt after a refresh did not open
        it, so it reads the turn from the callback's stored request."""
        if (turn_id := self._callback_turns.get(callback_id)) is not None:
            return turn_id
        request = self._delegate.get_request(callback_id)
        return request.invocation.turn_id if request is not None else None

    async def _close(
        self, callback_id: str, *, outcome: CallbackOutcome, turn_id: str | None
    ) -> None:
        # A stopped caller leaves its opening running: the resolution follows the opening.
        if (opening := self._openings.get(callback_id)) is not None:
            await asyncio.wait({opening})
        await self._delegate.close(callback_id)
        await self._publish_resolved(callback_id, outcome=outcome, turn_id=turn_id)

    async def _publish_resolved(
        self, callback_id: str, *, outcome: CallbackOutcome, turn_id: str | None
    ) -> None:
        """Publish the public resolution.

        Only an approval's answered outcome carries output: the applied answer. This
        Runtime answers other callbacks through the capability result, which reaches the
        session as the tool result of the call behind the callback, or as the hook's own
        effect when there is no call.
        """
        if callback_id in self._resolved_callback_ids:
            return
        await self._publish(
            f"{callback_id}:resolved",
            CallbackResolvedEvent(
                callback_id=self._public_callback_id(callback_id),
                outcome=outcome,
                turn_id=turn_id,
            ),
        )
        self._resolved_callback_ids.add(callback_id)

    async def _publish(
        self,
        lifecycle_id: str,
        event: CallbackOpenedEvent | CallbackResolvedEvent,
    ) -> None:
        await self._event_publisher.publish(
            SessionEventBatch(
                batch_id=f"{self._session_id}{CALLBACK_BATCH_MARKER}{lifecycle_id}",
                emitted_at=self._time_unix_ms(),
                events=[event],
            )
        )


def build_session_callback(
    request: CapabilityCallbackRequest,
    *,
    callback_id: str | None = None,
    tool: CallbackTool | None = None,
    approval_target: ApprovalFileTarget | None = None,
) -> SessionCallback:
    """Map a portable capability invocation to the public callback family.

    ``callback_id`` overrides the identity the public callback carries, for a Host
    that mints its own. It defaults to the Runtime's. ``tool`` describes the tool an
    approval asks about.

    Raises:
        ValueError: An approval comes without its ``tool``; an approval always names
            its tool's kind.
    """

    invocation = request.invocation
    public_id = callback_id if callback_id is not None else request.callback_id
    if isinstance(invocation, ApprovalCallbackInvocation):
        tool = _approval_tool(tool, public_id)
        return ApprovalCallback(
            id=public_id,
            turn_id=invocation.turn_id,
            tool_call_id=invocation.tool_call_id,
            title=f"Allow {invocation.name}?",
            description="The agent requested permission to run this tool.",
            input=invocation.input,
            tool_id=invocation.tool_id,
            name=invocation.name,
            tool_kind=tool.kind,
            tool_description=tool.description,
            input_schema=tool.input_schema,
            output_schema=tool.output_schema,
            tool_annotations=tool.annotations,
            tool_definition=tool.definition,
            tool_source=tool.source,
            resolved_path=(approval_target.resolved_path if approval_target is not None else None),
            outside_default_scope=(
                approval_target.outside_default_scope if approval_target is not None else None
            ),
        )
    if isinstance(invocation, SignInCallbackInvocation):
        return AuthCallback(
            id=public_id,
            turn_id=invocation.turn_id,
            tool_call_id=invocation.tool_call_id,
            requests=[
                AuthRequest(source=source.type, id=source.id, name=source.name, mode=source.mode)
                for source in invocation.sources
            ],
        )
    if isinstance(invocation, ProvidedToolInvocation):
        return ClientToolCallback(
            id=public_id,
            turn_id=invocation.turn_id,
            name=invocation.tool.qualified_name,
            input=invocation.arguments,
            tool_call_id=invocation.call_id,
            injected_session_inputs=dict(invocation.injected_session_inputs),
        )
    if isinstance(invocation, PreToolCallHookInvocation):
        tool = _approval_tool(tool, public_id)
        tool_id = hook_tool_id(invocation.tool_call)
        name = _hook_tool_call_name(invocation.tool_call)
        return ApprovalCallback(
            id=public_id,
            turn_id=invocation.turn_id,
            tool_call_id=invocation.tool_call.call_id,
            title=f"Allow {name or tool_id}?",
            description="The agent requested permission to run this tool.",
            input=invocation.tool_call.call.arguments,
            tool_id=tool_id,
            name=name,
            tool_kind=tool.kind,
            tool_description=tool.description,
            input_schema=tool.input_schema,
            output_schema=tool.output_schema,
            tool_annotations=tool.annotations,
            tool_definition=tool.definition,
            tool_source=tool.source,
            hook=invocation.binding_id,
        )
    if isinstance(invocation, HookInvocationBase):
        return ClientHookCallback(
            id=public_id,
            turn_id=invocation.turn_id,
            name=invocation.binding_id,
            # Session inputs travel only on the dedicated trusted field.
            input=invocation.model_dump(mode="json", exclude={"injected_session_inputs"}),
            injected_session_inputs=dict(invocation.injected_session_inputs),
        )
    raise TypeError(f"Unsupported callback invocation {type(invocation).__name__}")


def _approval_tool(tool: CallbackTool | None, callback_id: str) -> CallbackTool:
    if tool is None:
        raise ValueError(f"approval callback {callback_id!r} has no tool description")
    return tool


def build_capability_callback_result(
    request: CapabilityCallbackRequest,
    result: CallbackResult,
    *,
    allow_outside_default_scope_supported: bool = False,
) -> CapabilityCallbackResult:
    """Map one Session Protocol callback answer to a Runtime capability result.

    Raises:
        ValueError: The answer does not fit the callback: a hook's approval allowed for the
            session, an unsupported outside-default-scope opt-in, or a sign-in answer that
            leaves out a source the sign-in asks for. The host refuses the answer and the
            callback stays open.
    """

    invocation = request.invocation
    if isinstance(invocation, ApprovalCallbackInvocation):
        capability_result = _read_approval_answer(
            result,
            invocation=invocation,
            allow_outside_default_scope_supported=allow_outside_default_scope_supported,
        )
    elif isinstance(invocation, PreToolCallHookInvocation) and result.error is None:
        # A hook approval answer with an error fails its call below.
        decision = _read_approval_answer(
            result,
            hook=True,
            allow_outside_default_scope_supported=allow_outside_default_scope_supported,
        )
        if decision is ApprovalDecision.ALLOW_ONCE:
            capability_result = PreToolCallHookContinue(
                effective_arguments=dict(invocation.tool_call.call.arguments)
            )
        else:
            denial = decision.reason if isinstance(decision, ApprovalDenial) else _HOOK_DENIAL
            capability_result = PreToolCallHookSkip(
                reason=[core_protocol.TextContentBlock(text=denial)]
            )
    elif result.error is not None:
        capability_result = CapabilityInvocationFailed(
            error=core_protocol.ProtocolError(
                code=result.error.code or "callback_failed",
                message=result.error.message,
                retryable=False,
                details=result.error.details,
            )
        )
    elif isinstance(invocation, SignInCallbackInvocation):
        capability_result = _read_sign_in_answer(invocation, result)
    elif isinstance(invocation, ProvidedToolInvocation):
        capability_result = _client_tool_result(result)
    elif (decoded := _decode_hook_callback_result(result.output)) is not None:
        capability_result = decoded
    else:
        capability_result = CapabilityInvocationFailed(
            error=core_protocol.ProtocolError(
                code="unsupported_callback_result",
                message=f"Callback results do not support {type(invocation).__name__}",
                retryable=False,
                details=None,
            )
        )
    return CapabilityCallbackResult(
        callback_id=request.callback_id,
        result=capability_result,
    )


def _read_sign_in_answer(
    invocation: SignInCallbackInvocation,
    result: CallbackResult,
) -> SignInAnswer | CapabilityInvocationFailed:
    """Read the ``AuthResult`` answering a sign-in.

    Raises:
        ValueError: The answer names neither as connected nor as denied a source the sign-in
            asks for, so that a source the user has not acted on is never read as refused.
            The Session refuses the answer and the sign-in stays open.
    """

    if result.is_error:
        content = to_core_content(result.content) if result.content is not None else []
        return CapabilityInvocationFailed(error=tool_returned_error(content))
    try:
        answer = read_sign_in_answer(result.output)
    except ValidationError:
        return CapabilityInvocationFailed(
            error=core_protocol.ProtocolError(
                code="invalid_callback_result",
                message="The sign-in answer is not an AuthResult",
                retryable=False,
                details=None,
            )
        )
    answered = {*answer.connected, *answer.denied}
    if left_out := [source.id for source in invocation.sources if source.id not in answered]:
        raise ValueError(
            f"The sign-in answer leaves out {', '.join(left_out)}: name each source the "
            "sign-in asks for in connected or denied"
        )
    return answer


def _client_tool_result(result: CallbackResult) -> CapabilityInvocationResult:
    """A client tool's answer: its content blocks, else ``output`` as text, else nothing."""

    if result.content is None and result.output is None:
        # Nothing to show the model, rather than a literal "null".
        content: list[core_protocol.ContentBlock] = []
    elif result.content is None:
        text = (
            result.output if isinstance(result.output, str) else to_model_json_text(result.output)
        )
        content = [core_protocol.TextContentBlock(text=text)]
    else:
        try:
            content = to_core_content(result.content)
        except ValueError as error:
            return CapabilityInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="invalid_callback_result",
                    message=f"Client tool content is invalid: {error}",
                    retryable=False,
                    details=None,
                )
            )
    fields: dict[str, object] = {
        "content": content,
        "metadata": dict(result.meta or {}),
        "annotations": {**(result.meta or {}), **result.annotations},
    }
    if result.content is None or result.output is not None:
        fields["structured_content"] = result.output
    if not result.is_error:
        return ProvidedToolInvocationSucceeded.model_validate(fields)
    return ProvidedToolInvocationFailed.model_validate(
        {**fields, "error": tool_returned_error(content)}
    )


def _decode_hook_callback_result(output: JsonValue) -> CapabilityInvocationResult | None:
    """Decode one Hook callback answer naming its Runtime result type.

    The client sends a serialized Runtime result, e.g. ``{"type":
    "pre_agent_turn_continue", ...}``. An answer outside the contract returns
    ``None``.
    """

    if not isinstance(output, dict) or not isinstance(output.get("type"), str):
        return None
    payload = dict(output)
    try:
        return TypeAdapter(CapabilityInvocationResult).validate_python(payload)
    except ValidationError:
        return None


# The protocol's own answers are the only ones an approval takes: `AllowApproval` and
# `DenyApproval` refuse a field they do not have and a scope other than "once" or "session", so a
# misspelled scope cannot become "once". Any other output, `true` included, is refused.
_APPROVAL_ANSWER: TypeAdapter[AllowApproval | DenyApproval] = TypeAdapter(
    Annotated[AllowApproval | DenyApproval, Field(discriminator="decision")]
)

_UNREADABLE_APPROVAL_ANSWER = (
    "This approval answer neither allows nor denies, so the approval stays open. "
    'Answer with {"decision": "allow", "scope": "once"}, '
    '{"decision": "allow", "scope": "session"} or {"decision": "deny"}'
)
_UNREADABLE_HOOK_APPROVAL_ANSWER = (
    "This hook approval answer neither allows nor denies, so the approval stays open. "
    'Answer with {"decision": "allow", "scope": "once"} or {"decision": "deny"}'
)


def _read_approval_answer(
    result: CallbackResult,
    *,
    hook: bool = False,
    invocation: ApprovalCallbackInvocation | None = None,
    allow_outside_default_scope_supported: bool = False,
) -> ApprovalDecision | ApprovalDenial:
    """Read an answer to an approval; raise ``ValueError`` for an answer the approval refuses.

    A deny with a non-blank reason reads as an ``ApprovalDenial`` that carries it.

    The one rule for approval answers, which a local Session and a deployed Session's worker
    both apply when an answer arrives. A refused answer leaves the approval open.

    ``hook`` names an approval a pre-tool-call hook opened. It keeps no Session grant, so it
    refuses an allow for the session. Its caller reads a hook answer only without an error: an
    answer that carries one fails the call rather than being refused.
    """
    if result.error is not None:
        raise ValueError("Core approval answers cannot contain an error")
    try:
        answer = _APPROVAL_ANSWER.validate_python(result.output)
    except ValidationError as error:
        blank_reason = next(
            (item for item in error.errors() if item["type"] == BLANK_DENY_REASON_ERROR), None
        )
        if blank_reason is not None:
            raise ValueError(f"{blank_reason['msg']} The approval stays open.") from None
        raise ValueError(
            _UNREADABLE_HOOK_APPROVAL_ANSWER if hook else _UNREADABLE_APPROVAL_ANSWER
        ) from None
    if isinstance(answer, DenyApproval):
        if answer.reason is not None:
            return ApprovalDenial(reason=answer.reason)
        return ApprovalDecision.DENY
    if answer.allow_outside_default_scope:
        if hook:
            raise ValueError(
                "Hook approvals cannot allow calls outside default scope; "
                "allow this call within the default scope or deny it"
            )
        if not allow_outside_default_scope_supported:
            raise ValueError("This host does not support allowing calls outside default scope")
        if answer.scope != "once":
            raise ValueError("Allowing a call outside default scope requires scope 'once'")
        if (
            invocation is None
            or invocation.tool_id not in OUTSIDE_DEFAULT_SCOPE_FILE_TOOL_PATH_ARGUMENTS
        ):
            raise ValueError(
                "Allowing a call outside default scope is only supported for local file tools"
            )
        if invocation.tool_id == "file_system.edit":
            file_path = invocation.input.get("file_path")
            if isinstance(file_path, str) and file_path != file_path.strip():
                raise ValueError(
                    "Allowing edit outside default scope is refused when file_path has leading "
                    "or trailing whitespace because edit normalizes the path; allow within the "
                    "default scope or deny it"
                )
    if hook and answer.scope == "session":
        # A session scope on a hook approval would silently mean once.
        raise ValueError("Hook approvals cannot be allowed for the session; allow this call once")
    if answer.scope == "session":
        return ApprovalDecision.ALLOW_SESSION
    return ApprovalDecision.ALLOW_ONCE


def approval_requests_outside_default_scope(result: CallbackResult) -> bool:
    """Whether a validated approval answer opts in to one outside-default-scope file call."""
    if result.error is not None:
        return False
    try:
        answer = _APPROVAL_ANSWER.validate_python(result.output)
    except ValidationError:
        return False
    return isinstance(answer, AllowApproval) and answer.allow_outside_default_scope


def _hook_tool_call_name(call: core_protocol.HookToolCall) -> str | None:
    if isinstance(call.call, core_protocol.ProvidedToolCall):
        return call.call.tool_name
    # A builtin call carries only its stable id, which `tool_id` already holds;
    # `name` is the model-visible name, so it stays absent.
    return None


__all__ = [
    "ApprovalFileTarget",
    "ApprovalTargetResolver",
    "CALLBACK_BATCH_MARKER",
    "SessionEventCapabilityCallbackPort",
    "approval_requests_outside_default_scope",
    "build_capability_callback_result",
    "build_session_callback",
    "callback_kind",
    "public_callback_id",
]
