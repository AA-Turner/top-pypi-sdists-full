"""Adapt synchronous and asynchronous callables to capability handlers."""

import asyncio
import copy
import inspect
import traceback
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Literal, NamedTuple, Protocol, cast, runtime_checkable

from pydantic import JsonValue, TypeAdapter, ValidationError

from ...core import protocol as core_protocol
from ..logging import get_logger
from ..sandbox_loss import is_sandbox_lost_error, sandbox_lost_message
from .handlers import BoundCapabilityHandler
from .models import (
    CapabilityInvocation,
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    HookNotice,
    ProvidedToolInvocation,
)
from .partial_results import ActionResultReporter

logger = get_logger(__name__)

_CAPABILITY_RESULT_ADAPTER = TypeAdapter(CapabilityInvocationResult)

# The provided tool call whose callable runs now: the callable gets only the model's arguments.
_provided_tool_invocation: ContextVar[ProvidedToolInvocation | None] = ContextVar(
    "provided_tool_invocation", default=None
)


def current_provided_tool_invocation() -> ProvidedToolInvocation | None:
    """Return the provided tool call whose callable runs now, or None outside one.

    A callable gets only the model's arguments, so this is how it learns its call ID and turn ID.
    """

    return _provided_tool_invocation.get()


# The Action whose Tool or Hook callable runs now. A Tool reads it from its invocation, a Hook from
# the one it is given, so this is the one place both kinds share.
_capability_action_id: ContextVar[str | None] = ContextVar("capability_action_id", default=None)


def current_capability_action_id() -> str | None:
    """Return the ID of the Action whose Tool or Hook callable runs now, or None outside one.

    One provided tool call is one Action, and one Action calls every Hook bound at its point, so
    this names the call that a side effect of the callable belongs to. Use it to key a request the
    callable sends, so a retry of the same call sends under the same key and another call does not.
    Unlike the Turn ID it is never empty inside a call: an app's tool call runs in no Turn.
    """

    return _capability_action_id.get()


# The partial result reporter of that call, if its Host shows partial results.
_provided_tool_result_reporter: ContextVar[ActionResultReporter | None] = ContextVar(
    "provided_tool_result_reporter", default=None
)
# The reporter a Host passes to the provided tool call it invokes next in this process.
_passed_result_reporter: ContextVar[ActionResultReporter | None] = ContextVar(
    "passed_result_reporter", default=None
)


def current_provided_tool_result_reporter() -> ActionResultReporter | None:
    """Return the partial result reporter of the provided tool call whose callable runs now.

    `None` outside a call, or for a call whose Host shows no partial results. Read it once, with
    `current_provided_tool_invocation()`, when the callable starts, and keep it with the call's
    own state: code the callable runs later, such as another tool it calls directly, must not
    update this call's result.
    """

    return _provided_tool_result_reporter.get()


@contextmanager
def pass_result_reporter(reporter: ActionResultReporter | None) -> Iterator[None]:
    """Pass `reporter` to the provided tool call that the block invokes in this process.

    The Host that opens the reporter closes it when the call ends.
    """

    token = _passed_result_reporter.set(reporter)
    try:
        yield
    finally:
        _passed_result_reporter.reset(token)


# The notice sink of the running hook callable, if any.
type _HookNoticeSink = Callable[[HookNotice], Awaitable[None]]
_hook_notice_sink: ContextVar[_HookNoticeSink | None] = ContextVar("hook_notice_sink", default=None)
_passed_hook_notice_sink: ContextVar[_HookNoticeSink | None] = ContextVar(
    "passed_hook_notice_sink", default=None
)


async def emit_hook_notice(notice: HookNotice) -> None:
    """Publish a display-only notice for the running hook, or no-op outside one."""

    sink = _hook_notice_sink.get()
    if sink is None:
        return
    try:
        await sink(notice)
    except Exception as error:  # noqa: BLE001 - a hook notice is observational.
        logger.warning(
            "Harness hook notice publication failed",
            error_type=type(error).__name__,
            exc_info=error,
        )


@contextmanager
def pass_hook_notice_sink(sink: _HookNoticeSink | None) -> Iterator[None]:
    """Pass `sink` to the hook calls that the block invokes in this process."""

    token = _passed_hook_notice_sink.set(sink)
    try:
        yield
    finally:
        _passed_hook_notice_sink.reset(token)


@runtime_checkable
class CapabilityCallableAdapter(Protocol):
    """Host adapter that executes one callable-backed capability."""

    async def call(self, invocation: CapabilityInvocation) -> object: ...


class DirectCapabilityCallableAdapter(CapabilityCallableAdapter):
    """Call a Python function directly in the local process."""

    def __init__(
        self,
        handler: Callable[..., object],
        *,
        propagate_sandbox_loss: bool = False,
    ) -> None:
        self._handler = handler
        self._propagate_sandbox_loss = propagate_sandbox_loss

    async def call(
        self,
        invocation: CapabilityInvocation,
    ) -> object:
        # Set for a Tool and a Hook alike: what the callable sends is keyed on the call it runs in.
        action = _capability_action_id.set(invocation.action_id)
        try:
            if not isinstance(invocation, ProvidedToolInvocation):
                notice_sink = _passed_hook_notice_sink.get()
                tokens = (
                    _hook_notice_sink.set(notice_sink),
                    _passed_hook_notice_sink.set(None),
                )
                try:
                    result = self._handler(invocation)
                    if inspect.isawaitable(result):
                        result = await cast(Awaitable[object], result)
                    return result
                finally:
                    _passed_hook_notice_sink.reset(tokens[1])
                    _hook_notice_sink.reset(tokens[0])
            handler_kwargs = dict(invocation.arguments)
            # Absent kwarg means the tool declared no Session inputs.
            if invocation.injected_session_inputs:
                handler_kwargs["injected_session_inputs"] = copy.deepcopy(
                    invocation.injected_session_inputs
                )
            # The callable reaches its call's reporter only through the call: the reporter passed
            # for it is taken here, so nothing the callable invokes takes it again.
            reporter = _passed_result_reporter.get()
            tokens = (
                _provided_tool_invocation.set(invocation),
                _provided_tool_result_reporter.set(reporter),
                _passed_result_reporter.set(None),
            )
            try:
                result = self._handler(**handler_kwargs)
                if inspect.isawaitable(result):
                    result = await cast(Awaitable[object], result)
            finally:
                _passed_result_reporter.reset(tokens[2])
                _provided_tool_result_reporter.reset(tokens[1])
                _provided_tool_invocation.reset(tokens[0])
            return result
        except asyncio.CancelledError as error:
            task = asyncio.current_task()
            if task is not None and task.cancelling():
                raise
            # The callable's own error (it awaited something else that was cancelled): re-raised, it
            # would end the action as cancelled, and the turn would wait for it with no end.
            return _capability_execution_failure(invocation, error)
        except Exception as error:  # noqa: BLE001
            if not is_sandbox_lost_error(error):
                return _capability_execution_failure(invocation, error)
            if self._propagate_sandbox_loss:
                raise
            # The callable cannot know that this Session borrows its sandbox, so its own text may
            # promise a replacement that only the sandbox's owner triggers.
            return _capability_execution_failure(
                invocation, error, text=sandbox_lost_message(replaces_on_loss=False)
            )
        finally:
            _capability_action_id.reset(action)


class CallableBoundCapabilityHandler(BoundCapabilityHandler):
    """Invoke one callable adapter and validate its Runtime result contract."""

    def __init__(
        self,
        callable: CapabilityCallableAdapter,
    ) -> None:
        self._callable = callable

    async def invoke(
        self,
        invocation: CapabilityInvocation,
    ) -> CapabilityInvocationResult:
        result = await self._callable.call(invocation)
        return validate_capability_result(result)


def validate_capability_result(result: object) -> CapabilityInvocationResult:
    """Return a typed result or a terminal contract failure for malformed output."""

    try:
        return _CAPABILITY_RESULT_ADAPTER.validate_python(result)
    except ValidationError as error:
        return CapabilityInvocationFailed(
            error=core_protocol.ProtocolError(
                code="capability_contract_error",
                message=f"Capability handler returned an invalid result: {error}",
                retryable=False,
                details=None,
            )
        )


__all__ = [
    "CallableBoundCapabilityHandler",
    "CapabilityCallableAdapter",
    "CapabilitySubject",
    "DirectCapabilityCallableAdapter",
    "capability_execution_error",
    "capability_subject",
    "current_capability_action_id",
    "current_provided_tool_invocation",
    "current_provided_tool_result_reporter",
    "pass_result_reporter",
    "validate_capability_result",
]


class CapabilitySubject(NamedTuple):
    """The Tool or Hook a failed invocation ran, as a failure names it."""

    kind: Literal["tool", "hook"]
    name: str

    def details(self) -> dict[str, JsonValue]:
        """Return ``{"tool": name}`` or ``{"hook": name}`` for a failure's ``details``."""

        return {self.kind: self.name}


def capability_subject(invocation: CapabilityInvocation) -> CapabilitySubject:
    """Name what an invocation runs."""

    if isinstance(invocation, ProvidedToolInvocation):
        return CapabilitySubject("tool", invocation.tool.qualified_name)
    return CapabilitySubject("hook", invocation.binding_id)


def capability_execution_error(
    subject: CapabilitySubject, error_type: str, text: str
) -> core_protocol.ProtocolError:
    """The error a Tool or Hook's own exception becomes, naming it and the exception type.

    Every host builds this error here, whatever result type it wraps it in, so the message and the
    details read the same everywhere.
    """

    raised = f"raised {error_type}: {text}" if text else f"raised {error_type}"
    return core_protocol.ProtocolError(
        code="capability_execution_failed",
        message=f"{subject.kind.capitalize()} {subject.name!r} {raised}",
        retryable=False,
        details={**subject.details(), "error_type": error_type},
    )


def _capability_execution_failure(
    invocation: CapabilityInvocation,
    error: Exception | asyncio.CancelledError,
    *,
    text: str | None = None,
) -> CapabilityInvocationFailed:
    """Log the exception's traceback, and return the failure that names the Tool or Hook.

    The traceback exists only here: the failure keeps the exception's type and its text, or
    ``text`` in its place, not the object.
    """

    error_type = type(error).__name__
    subject = capability_subject(invocation)
    logger.warning(
        "capability_callable_failed",
        **{subject.kind: subject.name},
        action_id=invocation.action_id,
        error_type=error_type,
        # Text, not exc_info, which a console renderer can print with each frame's local variables;
        # under `stack`, which renderers print as is, not `exception`, for which structlog warns.
        stack="".join(traceback.format_exception(error)),
    )
    return CapabilityInvocationFailed(
        error=capability_execution_error(subject, error_type, str(error) if text is None else text)
    )
