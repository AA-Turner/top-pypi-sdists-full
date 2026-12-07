"""Callback participation bound to one client attachment, without owning callback lifetime."""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable, Collection, Iterable, Set
from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import TypeAdapter

from .models.callbacks import CallbackKind, CallbackResult, SessionCallback
from .models.common import SessionId
from .procedures.session import CallbacksTreeParams, CallbacksTreeResponse
from .transport import SessionCallbackSettledError, UnsupportedSessionProcedureError

if TYPE_CHECKING:
    from .client import SessionClient

type CallbackHandler = Callable[[SessionCallback], Awaitable[CallbackResult | None]]
type _TreeWatch = Callable[[CallbacksTreeParams], AsyncIterator[CallbacksTreeResponse]]

_KINDS = TypeAdapter(frozenset[CallbackKind])
_ROOT_AGENT_PATH = "/root"


@dataclass(frozen=True, slots=True)
class _PendingCallback:
    """A pending callback, keyed by owner and identity, as the handler receives it."""

    owner: SessionId
    callback: SessionCallback


class ClientCallbackProvider:
    """Serve explicitly claimed kinds on one Session and its descendants until this registration
    closes.

    The callbacks come from the transport's watch of the Session tree. A transport that cannot
    watch the tree serves this Session's own callbacks, read from the client state.
    Delivery tracking retains only callbacks still pending. The application receives
    the callback identity and owns idempotency of any external effect across detach
    or restart; this registration does not claim distributed exclusivity.
    """

    def __init__(
        self,
        client: "SessionClient",
        *,
        kinds: Collection[CallbackKind],
        handler: CallbackHandler,
        watch_tree: _TreeWatch | None,
        on_pending: Callable[[Set[tuple[SessionId, str]]], None] | None,
    ) -> None:
        self.session_id = client.session_id
        self.kinds = _KINDS.validate_python(kinds)
        if not self.kinds:
            raise ValueError("Callback provider claims must not be empty")
        self._client = client
        self._handler = handler
        self._watch_tree = watch_tree
        self._on_pending = on_pending
        self._pending: dict[tuple[SessionId, str], _PendingCallback] = {}
        self._delivered: set[tuple[SessionId, str]] = set()
        self._handlers: dict[tuple[SessionId, str], asyncio.Task[None]] = {}
        self._group: asyncio.TaskGroup | None = None
        self._task: asyncio.Task[None] | None = None
        self._watching_tree = False

    def start(self, group: asyncio.TaskGroup) -> None:
        self._task = group.create_task(self._run(), name=f"callback-provider:{self.session_id}")

    async def close(self) -> None:
        self._group = None
        task = self._task
        if task is None:
            return
        if not task.done():
            task.cancel()
        # The registration's TaskGroup reports failures to its waiting caller.
        await asyncio.gather(task, return_exceptions=True)

    def refresh(self) -> None:
        """Serve this Session's own callbacks from the client state, unless the tree is watched."""
        if self._watching_tree:
            return
        state = self._client.state
        parent_session_id = state.session.parent_session_id
        self._serve(
            _PendingCallback(
                owner=self.session_id,
                callback=_with_owner(
                    callback,
                    session_id=self.session_id,
                    parent_session_id=parent_session_id,
                    agent_path=_ROOT_AGENT_PATH if parent_session_id is None else None,
                ),
            )
            for callback in state.active_callbacks
        )

    def _serve(self, callbacks: Iterable[_PendingCallback]) -> None:
        group = self._group
        if group is None:
            return
        self._pending = {
            (item.owner, item.callback.id): item
            for item in callbacks
            if item.callback.kind in self.kinds
        }
        self._delivered.intersection_update(self._pending)
        for key in tuple(self._handlers):
            if key not in self._pending:
                self._handlers.pop(key).cancel()
        for key, item in self._pending.items():
            if key in self._delivered:
                continue
            self._delivered.add(key)
            self._handlers[key] = group.create_task(
                self._answer(item), name=f"callback:{item.owner}:{item.callback.id}"
            )
        if self._on_pending is not None:
            self._on_pending(self._pending.keys())

    async def _run(self) -> None:
        try:
            async with asyncio.TaskGroup() as group:
                # Serve nothing while the tree watch opens: a snapshot read then lists only this
                # Session's callbacks, and `on_pending` would report its descendants' as settled.
                watch = await _open_tree_watch(self._watch_tree, self.session_id)
                self._group = group
                if watch is None:
                    self.refresh()
                    async for _event in self._client.events():
                        self.refresh()
                    return
                self._watching_tree = True
                async for tree in watch:
                    self._serve(_tree_callbacks(tree))
        finally:
            self._group = None
            self._handlers.clear()
            self._delivered.clear()
            self._pending.clear()

    async def _answer(self, item: _PendingCallback) -> None:
        callback = item.callback
        result = await self._handler(callback)
        if result is None:
            return
        if result.callback_id != callback.id:
            raise ValueError("Callback provider answered a different callback identity")
        if self._client.session_id != self.session_id:
            raise ValueError("Callback provider cannot move to another Session")
        if (item.owner, callback.id) not in self._pending:
            return
        try:
            await self._client.answer_callback(
                result, session_id=None if item.owner == self.session_id else item.owner
            )
        except SessionCallbackSettledError:
            # Another attachment answered first, or the callback was cancelled. A manual
            # `answer_callback()` call still raises this error to its caller.
            return


async def _open_tree_watch(
    watch_tree: _TreeWatch | None, session_id: SessionId
) -> AsyncIterator[CallbacksTreeResponse] | None:
    """Start the tree watch, or return None when the transport cannot watch the tree."""

    if watch_tree is None:
        return None
    try:
        watch = watch_tree(CallbacksTreeParams(session_id=session_id))
        first = await anext(aiter(watch), None)
    except UnsupportedSessionProcedureError:
        return None
    return _resume_watch(first, watch)


async def _resume_watch(
    first: CallbacksTreeResponse | None, watch: AsyncIterator[CallbacksTreeResponse]
) -> AsyncIterator[CallbacksTreeResponse]:
    if first is None:
        return
    yield first
    async for tree in watch:
        yield tree


def _tree_callbacks(tree: CallbacksTreeResponse) -> Iterable[_PendingCallback]:
    for item in tree.callbacks:
        yield _PendingCallback(
            owner=item.session_id,
            callback=_with_owner(
                item.callback,
                session_id=item.session_id,
                parent_session_id=item.parent_session_id,
                agent_path=item.agent_path,
            ),
        )


def _with_owner(
    callback: SessionCallback,
    *,
    session_id: SessionId,
    parent_session_id: SessionId | None,
    agent_path: str | None,
) -> SessionCallback:
    return callback.model_copy(
        update={
            "session_id": session_id,
            "parent_session_id": parent_session_id,
            "agent_path": agent_path,
        }
    )


__all__ = ["CallbackHandler"]
