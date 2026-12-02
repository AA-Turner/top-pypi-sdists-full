"""The caller's Union sign-in, on a session's API reached through the data proxy.

``flyte``'s own Connect interceptors are not used for it, only its
credentials. They are written for the control plane's calls, which may all be
sent again: its retry interceptors send a call again when it fails as
unavailable or internal, a stream too and from its start, and its sign-in
interceptors do the same for an unknown error. On a session that runs a
command a second time: the network between the caller and the sandbox failing
must never do that.

So a call to a session carries the sign-in's headers and is sent once. It is
sent again only when it was refused as unauthenticated before anything came
back, which the platform's gateway does before the call reaches the session:
the credentials are refreshed, on flyte's event loop where its sign-in lives,
and the call goes out with the new ones. Whether a call may be repeated after
any other failure is its caller's to say (``SandboxClient``), which knows
which calls have the same effect twice.
"""

from __future__ import annotations

from typing import Any, AsyncIterator, Awaitable, Callable, Dict, Iterable, List, Optional, Tuple

from connectrpc.code import Code
from connectrpc.errors import ConnectError
from flyte.syncify import syncify


@syncify
async def _refresh(authenticator: Any, creds_id: Optional[str]) -> None:
    """Refreshes the credentials, unless another caller already has since
    ``creds_id``. On flyte's event loop: its authenticator guards a refresh
    with a lock of that loop."""
    await authenticator.refresh_credentials(creds_id=creds_id)


def _refused(e: ConnectError) -> bool:
    """Whether ``e`` is the gateway refusing the call's credentials (a 401)."""
    if e.code == Code.UNAUTHENTICATED:
        return True
    message = (e.message or "").lower()
    return "unauthenticated" in message or "unauthorized" in message


class SignIn:
    """A Connect interceptor: the headers of ``authenticators`` on each call,
    refreshed once if the call is refused before it has answered."""

    def __init__(self, authenticators: Callable[[], List[Any]]) -> None:
        self._authenticators = authenticators

    async def _headers(self, ctx: Any, previous: Optional[Dict[int, Any]] = None) -> Dict[int, Any]:
        """Puts each authenticator's headers on the call, in place of those
        ``previous`` put, and returns what it put."""
        # A method before connectrpc 0.11, a property since.
        headers = ctx.request_headers
        if callable(headers):
            headers = headers()
        put: Dict[int, Any] = {}
        for auth in self._authenticators():
            was = (previous or {}).get(id(auth))
            if was is not None:
                for key in was.headers:
                    headers.pop(key, None)
            now = await auth.get_auth_headers()
            if now is None:
                # Not signed in yet in this process: this signs in.
                await _refresh.aio(auth, None)
                now = await auth.get_auth_headers()
            if now is not None:
                headers.update(now.headers)
                put[id(auth)] = now
        return put

    async def _again(self, ctx: Any, put: Dict[int, Any], e: ConnectError) -> None:
        for auth in self._authenticators():
            was = put.get(id(auth))
            creds_id = was.creds_id if was is not None else None
            note = getattr(auth, "note_refusal", None)
            if note is not None:
                note(e.code, creds_id)
            await _refresh.aio(auth, creds_id)
        await self._headers(ctx, put)

    async def intercept_unary(self, call_next: Callable[[Any, Any], Awaitable[Any]], request: Any, ctx: Any) -> Any:
        put = await self._headers(ctx)
        try:
            return await call_next(request, ctx)
        except ConnectError as e:
            if not _refused(e):
                raise
            await self._again(ctx, put, e)
            return await call_next(request, ctx)

    async def intercept_server_stream(
        self, call_next: Callable[[Any, Any], AsyncIterator[Any]], request: Any, ctx: Any
    ) -> AsyncIterator[Any]:
        put = await self._headers(ctx)
        answered = False
        try:
            async for response in call_next(request, ctx):
                answered = True
                yield response
            return
        except ConnectError as e:
            # Once it has answered, the session has the call: never again.
            if answered or not _refused(e):
                raise
            await self._again(ctx, put, e)
        async for response in call_next(request, ctx):
            yield response


def _makes_calls(interceptor: Any) -> bool:
    """Whether ``interceptor`` wraps the call itself (and so can send it
    again), rather than only seeing its metadata."""
    return any(hasattr(interceptor, name) for name in _CALLS)


_CALLS = ("intercept_unary", "intercept_server_stream", "intercept_client_stream", "intercept_bidi_stream")


def session_interceptors(flyte_interceptors: Iterable[Any]) -> Tuple[Any, ...]:
    """The interceptors of a session's API, from those of flyte's sign-in:
    the ones that only add metadata (a request id) as they are, and one
    :class:`SignIn` for the credentials of those that sign calls. The rest
    (its retries) are left out."""
    flyte_interceptors = tuple(flyte_interceptors)
    kept = tuple(i for i in flyte_interceptors if not _makes_calls(i))
    signers = [i for i in flyte_interceptors if _makes_calls(i) and hasattr(i, "authenticator")]
    if not signers:
        return kept

    def authenticators() -> List[Any]:
        # Each is built on first use, and shared by the interceptors of one sign-in.
        found: List[Any] = []
        for signer in signers:
            auth = signer.authenticator
            if not any(auth is a for a in found):
                found.append(auth)
        return found

    return (*kept, SignIn(authenticators))
