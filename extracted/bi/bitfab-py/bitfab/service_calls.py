from __future__ import annotations

import contextlib
import sys
import threading
import weakref
from collections.abc import Callable, Iterator
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, TypeVar

from bitfab.constants import _replay_context, replay_item_is_running
from bitfab.recorded_states import update_recorded_state
from bitfab.sandbox import (
    SANDBOX_SESSION_KEY,
    current_session,
    fail_replay_item,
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
    """Raised during a replay when a call is kept from the real service.

    A sandbox refused the call, or nothing answered it. The replay item fails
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
        f"a {integration} call ran during a replay while {integration} recording "
        f"is off, its default here. Bitfab records {integration} calls only once "
        f"you turn them on (they carry your users' data), so if the run being "
        f"replayed had it off too, the {integration} sandbox starts with nothing "
        f"that run read. Turn recording on where the original runs with "
        f'Bitfab(integrations={{"{integration}": True}}) or '
        f"BITFAB_ENABLED_INTEGRATIONS={integration}; turn it off by name "
        f'(integrations={{"{integration}": False}}) to stop this warning.',
    )


def current_call() -> ServiceCall | None:
    return _current.get()


def replaying() -> bool:
    return _replay_context.get() is not None or replay_item_is_running()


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


def holds_back(integration: str) -> bool:
    return replaying() or seeding_with(integration)


def held_back_in_context(integration: str) -> bool:
    return _replay_context.get() is not None or seeding_with(integration)


def replaying_without_context() -> bool:
    return _replay_context.get() is None and replay_item_is_running()


def sandbox_on(name: str) -> bool:
    if _replay_context.get() is None and seeding_session() is None:
        return replay_item_is_running()
    session = current_session()
    return session is not None and session.find_named(name) is not None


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


def held_back_without_context(what: str) -> ServiceCallHeldBackError:
    return refuse(
        ServiceCallHeldBackError(
            f"{what} was held back: a replay is running in this process and "
            "this call carries no replay context, so Bitfab cannot tell it apart "
            "from a call the replay made. Make the call inside the replayed "
            "function's context, for example by passing it along with "
            "contextvars.copy_context() when handing work to another thread, or "
            "turn on Bitfab(trace_across_threads=True)."
        )
    )


def _inside_trace() -> bool:
    from_client = sys.modules.get("bitfab.client")
    return from_client is not None and bool(from_client._get_span_stack())


def _send_current(**_params: Any) -> Any:
    call = _current.get()
    if call is None:
        raise RuntimeError("Bitfab could not find the service call to send.")
    if holds_back(call.integration):
        raise refuse(
            ServiceCallHeldBackError(
                f"{call.method} was held back during replay so it never reaches "
                "the real service: no sandbox answered it and the original trace "
                "has no recorded output for it. Pass a sandbox for this service "
                "to replay, or record the call on the original trace."
            )
        )
    return call.send()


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
    replay_ctx = _replay_context.get()
    if replay_ctx is not None:
        session = replay_ctx.get(SANDBOX_SESSION_KEY)
        alive = _alive_clients()
        client = getattr(session, "client", None) or (alive[0] if alive else None)
        if client is None:
            raise refuse(
                ServiceCallHeldBackError(
                    f"{call.method} was held back during replay: no Bitfab client "
                    "is set up."
                )
            )
        _warn_replayed_while_off_by_default(client, call.integration)
    elif replay_item_is_running():
        raise held_back_without_context(call.method)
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
