from __future__ import annotations

import sys
import threading
import weakref
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from bitfab.constants import _replay_context, replay_item_is_running
from bitfab.recorded_states import update_recorded_state
from bitfab.sandbox import SANDBOX_SESSION_KEY
from bitfab.warn_once import warn_once


@dataclass(frozen=True)
class ServiceCall:
    integration: str
    method: str
    params: dict[str, Any]
    send: Callable[[], Any]
    request: Any = None


class ServiceCallHeldBackError(RuntimeError):
    pass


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


def _inside_trace() -> bool:
    from_client = sys.modules.get("bitfab.client")
    return from_client is not None and bool(from_client._get_span_stack())


def _send_current(**_params: Any) -> Any:
    call = _current.get()
    if call is None:
        raise RuntimeError("Bitfab could not find the service call to send.")
    if replaying():
        raise ServiceCallHeldBackError(
            f"{call.method} was held back during replay so it never reaches the "
            "real service: no sandbox answered it and the original trace has no "
            "recorded output for it. Pass a sandbox for this service to replay, "
            "or record the call on the original trace."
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
    if _replay_context.get() is not None or replay_item_is_running():
        return True
    return recording_client(integration) is not None


def recording_mode(integration: str) -> str | None:
    if replaying():
        return None
    client = recording_client(integration)
    return getattr(client, "_integration_modes", {}).get(integration)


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


def held_back_without_replay_context(subject: str) -> ServiceCallHeldBackError:
    return ServiceCallHeldBackError(
        f"{subject} was held back: a replay is running in this process and "
        "this call carries no replay context, so Bitfab cannot tell it apart "
        "from a call the replay made. Make the call inside the replayed "
        "function's context, for example by passing it along with "
        "contextvars.copy_context() when handing work to another thread, or "
        "turn on Bitfab(trace_across_threads=True)."
    )


def lost_replay_context() -> bool:
    return _replay_context.get() is None and replay_item_is_running()


def run(call: ServiceCall) -> Any:
    replay_ctx = _replay_context.get()
    if replay_ctx is not None:
        session = replay_ctx.get(SANDBOX_SESSION_KEY)
        alive = _alive_clients()
        client = getattr(session, "client", None) or (alive[0] if alive else None)
        if client is None:
            raise ServiceCallHeldBackError(
                f"{call.method} was held back during replay: no Bitfab client is set up."
            )
        _warn_replayed_while_off_by_default(client, call.integration)
    elif replay_item_is_running():
        raise held_back_without_replay_context(call.method)
    else:
        client = recording_client(call.integration)
        if client is None:
            return call.send()
    tokens = (
        _current.set(call),
        content_withheld.set(
            None if _records(client, call.integration) else call.integration
        ),
    )
    try:
        return _traced_call(client, call.method)(**call.params)
    finally:
        content_withheld.reset(tokens[1])
        _current.reset(tokens[0])
