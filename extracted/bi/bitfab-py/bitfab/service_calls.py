from __future__ import annotations

import contextlib
import sys
import threading
import weakref
from collections.abc import Callable, Iterator
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, TypeVar

from bitfab.constants import (
    _replay_context,
    _seed_context,
    replay_item_is_running,
    sandboxed_run_is_running,
)
from bitfab.mock_override import MockOverrideCtx, SpanNodeMeta
from bitfab.real_services import calls_real_service
from bitfab.recorded_states import update_recorded_state
from bitfab.sandbox import (
    SANDBOX_SESSION_KEY,
    SandboxSession,
    current_session,
    fail_replay_item,
    is_live_sandbox,
    lost_context_session,
    seeding_session,
    seeding_with,
)
from bitfab.warn_once import warn_once


@dataclass(frozen=True)
class ServiceCall:
    integration: str
    method: str
    params: dict[str, Any]
    send: Callable[[], Any]
    request: Any = None


class ServiceCallHeldBackError(RuntimeError):
    """Raised during a scenario run when a call is kept from the real service.

    A sandbox refused the call, or nothing answered it. The scenario run fails
    even if your code catches this error.
    """


REPLIES = "replies"
WHOLE_OBJECTS = "whole objects"
ACCOUNTS = "account list"


_Refusal = TypeVar("_Refusal", bound=ServiceCallHeldBackError)
_lock = threading.Lock()
_clients: list[weakref.ReferenceType[Any]] = []
_traced: dict[tuple[int, str], Any] = {}
_current: ContextVar[ServiceCall | None] = ContextVar(
    "bitfab_current_service_call", default=None
)
content_withheld: ContextVar[str | None] = ContextVar(
    "bitfab_service_call_content_withheld", default=None
)


def register_client(client: Any) -> None:
    with _lock:
        _clients[:] = [ref for ref in _clients if ref() is not None]
        _clients.append(weakref.ref(client))


def _alive_clients() -> list[Any]:
    with _lock:
        alive = [ref() for ref in reversed(_clients)]
    return [client for client in alive if client is not None]


def _records(client: Any, integration: str) -> bool:
    return integration not in getattr(client, "_disabled_integrations", ())


def _warn_replayed_while_off_by_default(client: Any, integration: str) -> None:
    if integration not in getattr(client, "_integrations_off_by_default", ()):
        return
    warn_once(
        f"integration-off-by-default:{integration}",
        f"a {integration} call ran during a scenario run while {integration} recording "
        f"is off, its default here. Bitfab records {integration} calls only once "
        f"you turn them on (they carry your users' data), so if the run being "
        f"run again had it off too, the {integration} sandbox starts with nothing "
        f"that run read. Turn recording on where the original runs with "
        f'Bitfab(integrations={{"{integration}": True}}) or '
        f"BITFAB_ENABLED_INTEGRATIONS={integration}; turn it off by name "
        f'(integrations={{"{integration}": False}}) to stop this warning.',
    )


def current_call() -> ServiceCall | None:
    return _current.get()


def replaying() -> bool:
    return (
        _replay_context.get() is not None
        or replay_item_is_running()
        or lost_replay_context()
    )


def lost_replay_context() -> bool:
    return (
        _replay_context.get() is None
        and _seed_context.get() is None
        and sandboxed_run_is_running()
    )


def active_session() -> SandboxSession | None:
    return lost_context_session() if lost_replay_context() else current_session()


_sending_own_call: ContextVar[bool] = ContextVar(
    "bitfab_sending_own_call", default=False
)


@contextlib.contextmanager
def sending_own_call() -> Iterator[None]:
    token = _sending_own_call.set(True)
    try:
        yield
    finally:
        _sending_own_call.reset(token)


def sends_own_call() -> bool:
    return _sending_own_call.get()


_allowed_host: ContextVar[str | None] = ContextVar("bitfab_allowed_host", default=None)


@contextlib.contextmanager
def connecting_to(host: str) -> Iterator[None]:
    token = _allowed_host.set(normal_host(host))
    try:
        yield
    finally:
        _allowed_host.reset(token)


def may_connect_to(host: str) -> bool:
    return _allowed_host.get() == normal_host(host)


def sandboxing() -> bool:
    return replaying() or seeding_session() is not None


def left_to_the_service(integration: str) -> bool:
    if not sandboxing():
        return False
    if calls_real_service(integration):
        return True
    session = active_session()
    return session is not None and session.leaves_to_the_service(integration)


def holds_back(integration: str) -> bool:
    return (replaying() or seeding_with(integration)) and not left_to_the_service(
        integration
    )


def held_back_in_context(integration: str) -> bool:
    return (
        _replay_context.get() is not None or seeding_with(integration)
    ) and not left_to_the_service(integration)


def sandbox_on(name: str) -> bool:
    if not sandboxing():
        return False
    session = active_session()
    return session is not None and session.answers_now(name)


def normal_host(host: str | None) -> str:
    text = (host or "").strip().lower()
    if text.startswith("["):
        return text.split("]", 1)[0] + "]"
    if text.count(":") == 1:
        text = text.split(":", 1)[0]
    return text.rstrip(".")


def refuse(
    error: _Refusal, fail: Callable[[BaseException], None] = fail_replay_item
) -> _Refusal:
    fail(error)
    return error


def _inside_trace() -> bool:
    from_client = sys.modules.get("bitfab.client")
    return from_client is not None and bool(from_client._get_span_stack())


def _held_back(method: str) -> ServiceCallHeldBackError:
    return ServiceCallHeldBackError(
        f"{method} was held back during a scenario run so it never reaches the real "
        "service: no sandbox answered it and the original trace has no recorded "
        "output for it. Pass a sandbox for this service to run_scenarios(), or record the "
        "call on the original trace."
    )


def _send_current(**_params: Any) -> Any:
    call = _current.get()
    if call is None:
        raise RuntimeError("Bitfab could not find the service call to send.")
    if holds_back(call.integration):
        raise refuse(_held_back(call.method))
    return call.send()


def _warn_lost_replay_context(method: str) -> None:
    warn_once(
        f"lost-replay-context:{method}",
        f"{method} ran during a scenario run or a seed without the run's context, so Bitfab "
        "cannot tell which scenario run it belongs to. It was answered by a "
        "sandbox shared by every such call, which has none of that run's "
        "earlier calls, and it is not recorded on the run's trace. It was not "
        "sent to the real service. This happens when the call runs from work "
        "started outside the function being run, such as a queue, pool or worker "
        "created before the scenario run. Make the call from inside that "
        "function to keep it with its trace.",
    )


def _no_original_output() -> Any:
    raise RuntimeError(
        "A sandbox answers from its own state; read the original trace in its "
        "start function instead of get_original_output()."
    )


def _answer_without_span(session: SandboxSession | None, call: ServiceCall) -> Any:
    node = SpanNodeMeta(
        trace_function_key=call.method, span_name=call.method, type="function"
    )
    sandbox = session.find(node) if session is not None else None
    if session is None or sandbox is None or is_live_sandbox(sandbox):
        raise refuse(_held_back(call.method))
    token = _current.set(call)
    try:
        return session.answer(
            sandbox,
            MockOverrideCtx(
                node=node,
                inputs=[],
                kwargs=dict(call.params),
                get_original_output=_no_original_output,
            ),
            lambda _report: None,
        )
    finally:
        _current.reset(token)


def _traced_call(client: Any, method: str) -> Any:
    key = (id(client), method)
    traced = _traced.get(key)
    if traced is None:

        def runner(**params: Any) -> Any:
            return _send_current(**params)

        runner.__name__ = method.replace(".", "_")
        runner.__qualname__ = runner.__name__
        traced = client._integration_span(
            method,
            name=method,
            type="function",
            mock_on_replay=True,
            keeps_own_key=True,
        )(runner)
        _traced[key] = traced
    return traced


def recording_client(integration: str) -> Any:
    if left_to_the_service(integration):
        return None
    client = next((c for c in _alive_clients() if _records(c, integration)), None)
    if client is not None and _inside_trace():
        return client
    return None


def is_recorded(integration: str) -> bool:
    if holds_back(integration):
        return True
    return recording_client(integration) is not None


def recording_mode(integration: str) -> str | None:
    if holds_back(integration):
        return None
    client = recording_client(integration)
    return getattr(client, "_integration_modes", {}).get(integration)


def _sandbox_needs(client: Any, integration: str) -> frozenset[str] | None:
    needs = getattr(client, "_sandbox_recording_needs", None) or {}
    return needs.get(integration)


def records_part(integration: str, part: str, without_sandbox_setting: bool) -> bool:
    if holds_back(integration):
        return False
    client = recording_client(integration)
    if client is None:
        return False
    needs = _sandbox_needs(client, integration)
    return without_sandbox_setting if needs is None else part in needs


def _withholds_replies(client: Any, integration: str) -> bool:
    if not _records(client, integration):
        return True
    needs = _sandbox_needs(client, integration)
    return needs is not None and REPLIES not in needs


def save_recorded_sandbox_state(
    integration: str, sandbox: str, trace_id: str, state: Any
) -> None:
    client = recording_client(integration)
    if client is None:
        return

    def replace(holder: dict[str, Any]) -> None:
        holder["state"] = state

    update_recorded_state(
        trace_id,
        sandbox,
        dict,
        replace,
        lambda holder: holder["state"],
        lambda latest, version: client.http_client.send_sandbox_store_write(
            trace_id, sandbox, latest, version
        ),
    )


def run(call: ServiceCall) -> Any:
    """Run one call to an outside service through a span named for the call.

    Outside a scenario run the call is sent, and recorded when a client records its
    integration inside a trace. During a scenario run it is never sent: inside a
    trace it is answered by the scenario run's sandbox or the original trace's
    recorded output; outside a trace, by the item's sandbox without a span;
    and when it lost the run's context, by a sandbox shared by every such
    call, with a warning. A call nothing answers raises
    ``ServiceCallHeldBackError``. A call outside the traced function, to a
    service whose sandbox is set ``inside_trace_only``, is sent and not
    recorded, and so is a call to a service ``without_sandbox`` names.
    """
    if left_to_the_service(call.integration):
        return call.send()
    if lost_replay_context():
        _warn_lost_replay_context(call.method)
        return _answer_without_span(lost_context_session(), call)
    replay_ctx = _replay_context.get()
    if replay_ctx is not None and not _inside_trace():
        session = replay_ctx.get(SANDBOX_SESSION_KEY)
        return _answer_without_span(
            session if isinstance(session, SandboxSession) else None, call
        )
    if replay_ctx is not None:
        session = replay_ctx.get(SANDBOX_SESSION_KEY)
        alive = _alive_clients()
        client = getattr(session, "client", None) or (alive[0] if alive else None)
        if client is None:
            raise refuse(
                ServiceCallHeldBackError(
                    f"{call.method} was held back during a scenario run: no Bitfab client "
                    "is set up."
                )
            )
        _warn_replayed_while_off_by_default(client, call.integration)
    else:
        seeding = seeding_session() if seeding_with(call.integration) else None
        client = (
            seeding.client
            if seeding is not None
            else recording_client(call.integration)
        )
        if client is None:
            return call.send()
    withheld = (
        _withholds_replies(client, call.integration)
        if replay_ctx is None and not seeding_with(call.integration)
        else not _records(client, call.integration)
    )
    tokens = (
        _current.set(call),
        content_withheld.set(call.integration if withheld else None),
    )
    try:
        return _traced_call(client, call.method)(**call.params)
    finally:
        content_withheld.reset(tokens[1])
        _current.reset(tokens[0])
