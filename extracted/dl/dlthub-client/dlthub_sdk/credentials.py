"""How the SDK gets the control-plane credential, and renews it.

A caller with a static token passes it to :func:`~dlthub_sdk.connect` and needs
none of this. A caller whose credential rotates implements :class:`Credentials`,
for example the CLI with a refresh token, or a long-lived server. Then the SDK
keeps its own HTTP clients.

A class implements these protocols without inheriting from them. A subclass that
does not define :meth:`Credentials.refreshed` inherits a method that gives up
silently. mypy reports a missing method at the ``connect(credentials=...)`` call.
"""

# A leaf module: it imports nothing else from the package, and nothing from httpx.
from __future__ import annotations

# Python internals
from typing import TYPE_CHECKING, Protocol


class Credentials(Protocol):
    """A control-plane credential that the SDK reads before each request.

    A caller implements this protocol for a credential that changes during the
    life of the client. The SDK never stores what :meth:`token` returns, so a
    rotation takes effect on the next request.
    """

    def token(self) -> str:
        """Return the credential to send now.

        The SDK calls this method before every control-plane request. An
        implementation that renews early does it here.

        Returns:
            The bearer token.
        """
        ...

    def refreshed(self) -> str | None:
        """Renew the credential after the runtime rejected it.

        The SDK calls this method at most once per request, and only after a 401.
        A ``None`` return makes the rejection final, and the caller gets
        ``NotAuthenticated``.

        Returns:
            A token to retry with, or ``None`` to give up.
        """
        ...


class AsyncCredentials(Protocol):
    """The awaited twin of :class:`Credentials`, for ``connect_async``."""

    async def token(self) -> str:
        """Return the credential to send now.

        Returns:
            The bearer token.
        """
        ...

    async def refreshed(self) -> str | None:
        """Renew the credential after the runtime rejected it.

        Returns:
            A token to retry with, or ``None`` to give up.
        """
        ...


class _Static:
    """What ``connect(token=...)`` becomes, so there is one credential path.

    Args:
        token: The credential, which never changes.
    """

    def __init__(self, token: str) -> None:
        self._token = token

    def token(self) -> str:
        return self._token

    def refreshed(self) -> str | None:
        # Nothing to renew from: a static token that is rejected stays rejected.
        return None


class _AsyncStatic:
    """The awaited twin of :class:`_Static`.

    Args:
        token: The credential, which never changes.
    """

    def __init__(self, token: str) -> None:
        self._token = token

    async def token(self) -> str:
        return self._token

    async def refreshed(self) -> str | None:
        return None


if TYPE_CHECKING:

    def _statics_match_the_protocols(sync: _Static, asynchronous: _AsyncStatic) -> None:
        """Bind each static credential to its protocol, so drift fails mypy.

        Args:
            sync: The blocking one.
            asynchronous: The awaiting one.
        """
        _sync: Credentials = sync
        _async: AsyncCredentials = asynchronous
        del _sync, _async


__all__ = ["AsyncCredentials", "Credentials"]
