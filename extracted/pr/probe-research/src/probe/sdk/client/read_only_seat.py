"""A read-only person's explicit client (team-seats D23): it reads as any other, its runs record nothing, and a write
the server refuses for the seat answers None with one warning, as a disabled client's does, so a script keeps running."""

from __future__ import annotations

import functools
from collections.abc import Callable
from contextvars import ContextVar
from types import MethodType
from typing import Any

from .. import errors
from ..delivery.notices import DropCause
from ..settings.read_only_seat import (
    fetch_read_only_seat,
    is_read_only_refusal,
    get_remembered_seat,
    warn_nothing_recorded,
)
from .client import Client
from .disabled import DisabledClient
from .resource import Resource

#: Inside a call the script made: only that call answers None, never one it makes itself and reads the answer of.
_is_in_call: ContextVar[bool] = ContextVar("probe_seat_client_call", default=False)


class ReadOnlySeatClient(Client):
    """What `Client()` is while its login's seat is read-only. The server decides what a write is, so nothing here lists
    the methods that are one, and a client kept past a promotion writes again."""

    def run(self, **run_kw: Any) -> Any:
        seat = fetch_read_only_seat(self._seat_key)
        if seat is None:
            return super().run(**run_kw)
        warn_nothing_recorded(seat)
        return DisabledClient().run(**run_kw)

    def _note_drop(self, detail: str, error: BaseException, cause: DropCause) -> None:
        seat = get_remembered_seat(self._seat_key)
        if cause is not DropCause.READ_ONLY_SEAT or seat is None:
            super()._note_drop(detail, error, cause)
        else:
            warn_nothing_recorded(seat)  # the one line, not a second for the queue

    def __getattribute__(self, name: str) -> Any:
        value = super().__getattribute__(name)
        if name.startswith("_"):
            return value
        if isinstance(value, Resource):
            return _SeatResource(self, value)
        return _skip_refused(self, value) if isinstance(value, MethodType) else value


class _SeatResource:
    """`client.edits`, `client.charts`, ...: their methods skip a refused write too."""

    def __init__(self, client: Client, resource: Resource) -> None:
        self._client, self._resource = client, resource

    def __getattr__(self, name: str) -> Any:
        value = getattr(self._resource, name)
        return _skip_refused(self._client, value) if isinstance(value, MethodType) else value


def _skip_refused(client: Client, method: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(method)
    def call(*args: Any, **kwargs: Any) -> Any:
        if _is_in_call.get():
            return method(*args, **kwargs)
        inside = _is_in_call.set(True)
        try:
            return method(*args, **kwargs)
        except errors.ScopeError as exc:
            is_strict = kwargs.get("strict") or kwargs.get("raise_permanent") or client.raise_permanent
            seat = get_remembered_seat(client._seat_key)
            if is_strict or not client.fail_open or seat is None or not is_read_only_refusal(exc.detail):
                raise
            warn_nothing_recorded(seat)
            return None
        finally:
            _is_in_call.reset(inside)

    return call
