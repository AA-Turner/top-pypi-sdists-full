"""The root namespace, reached from `connect` / `connect_async`."""

from __future__ import annotations

# Python internals
from collections.abc import Awaitable
from typing import Any, cast, overload

# Current package
from dlthub_sdk._glue.base import Namespace
from dlthub_sdk._glue.context import Async, M, Sync
from dlthub_sdk.domain.caller import Caller
from dlthub_sdk.domain.dataplanes import Dataplanes
from dlthub_sdk.domain.organizations import Organizations
from dlthub_sdk.domain.workspaces import Workspaces


class Runtime(Namespace[M]):
    """Entry point to the runtime.

    :func:`~dlthub_sdk.connect` and :func:`~dlthub_sdk.connect_async` build one.
    `M` records which one, so every object reached from it stays in the same mode.

    It is also a context manager (`with dlthub_sdk.connect(...) as runtime:`),
    which closes it at the end of the block.

    A `Runtime` from `connect_async` needs `async with`. A plain `with` raises
    `TypeError`.
    """

    @property
    def organizations(self) -> Organizations[M]:
        """The organizations of the caller.

        Returns:
            Every organization that the caller belongs to.
        """
        return Organizations(self._ctx)

    @property
    def dataplanes(self) -> Dataplanes[M]:
        """The data planes that can hold a workspace.

        Returns:
            Every data plane that this caller can choose from. It needs no
            organization or workspace.
        """
        return Dataplanes(self._ctx)

    @property
    def workspaces(self) -> Workspaces[M]:
        """The workspaces of the organization in scope.

        Returns:
            A collection scoped to the organization given at connect time.
        """
        return Workspaces(self._ctx)

    @overload
    def me(self: Runtime[Sync]) -> Caller[Sync]: ...

    @overload
    def me(self: Runtime[Async]) -> Awaitable[Caller[Async]]: ...

    def me(self) -> Caller[Any] | Awaitable[Caller[Any]]:
        """Return the person that this token belongs to.

        It works with a user token or a personal API key. The runtime refuses a
        workspace API key and the identity of a job run. :meth:`Organization.me`
        and :meth:`Workspace.me` answer for those too.

        The call has side effects. It accepts the pending invitations of the
        person. On the first call, it also creates a personal organization and a
        playground workspace.

        Returns:
            The caller, with every organization that the person belongs to. Async
            mode returns an awaitable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs, for
                example with a workspace API key. `message` says why.
            NotAuthenticated: The token is missing, malformed, or rejected.
        """
        return self._ctx.run(lambda t: t.get_me(), Caller._from_payload)

    @overload
    def close(self: Runtime[Sync]) -> None: ...

    @overload
    def close(self: Runtime[Async]) -> Awaitable[None]: ...

    def close(self) -> Any:
        """Release the connections that this client holds.

        Every object reached from the client shares those connections. After
        close, a call from any of them raises `RuntimeError`.

        Returns:
            `None`. Async mode returns an awaitable.
        """
        return self._ctx.close()

    def __enter__(self: Runtime[Sync]) -> Runtime[Sync]:
        return self

    def __exit__(self, *exc: object) -> None:
        # Only the typing-only __enter__ annotation keeps an async Runtime, whose
        # close() returns an un-awaited coroutine, from getting here.
        if self._ctx.is_async:
            raise TypeError(
                "an async Runtime does not support 'with'. "
                "Use 'async with', or await close()."
            )
        self._ctx.close()

    async def __aenter__(self: Runtime[Async]) -> Runtime[Async]:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await cast("Awaitable[None]", self._ctx.close())
