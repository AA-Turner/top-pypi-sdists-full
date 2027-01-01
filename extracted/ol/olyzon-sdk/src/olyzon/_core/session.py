"""Sessions: a Clerk credential exchanged at the STS for an Olyzon session bound
to this client's DPoP key (spec §4.2), kept until shortly before it expires;
the STS also issues a grant's session to the grant's actor (spec §6.3). The
TypeScript SDK's `core/session.ts`, for both `Client` (threads) and
`AsyncClient` (asyncio or trio): the exchange is written once, as httpx2 auth
flows, and sent by either an `httpx2.Client` or an `httpx2.AsyncClient`.
"""

from __future__ import annotations

import base64
import inspect
import json
import threading
import time
from collections.abc import Awaitable, Callable, Generator, Mapping
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode, urlsplit

import anyio
import httpx2

from .contracts import (
    ACCESS_TOKEN_TYPE,
    CLERK_TOKEN_TYPE,
    GRANT_TOKEN_TYPE,
    TOKEN_EXCHANGE_GRANT,
)
from .dpop import DpopKey
from .errors import StsError

#: Any Clerk credential, read again at every exchange; `None` when signed out.
#: An `AsyncClient` also takes a coroutine function.
ClerkTokenSource = Callable[[], str | None] | Callable[[], Awaitable[str | None]]


@dataclass(frozen=True)
class Session:
    """An Olyzon session."""

    #: The session JWT, sent as `Authorization: DPoP <token>`.
    token: str = field(repr=False)
    #: Its claims (`sub`, `kind`, `org`, `scopes`, `cred`, `name`, `email`, …), read
    #: without verifying them: the services verify the session.
    claims: dict[str, Any]
    #: When it expires, on this machine's clock (`time.time()`).
    expires_at: float


@dataclass(frozen=True)
class GrantReference:
    """A grant, as its actor keeps it (spec §6.4): its ID and its org. The STS's
    `Grant` (from `create_grant`) has both, and works too."""

    id: str
    org: str


@dataclass(frozen=True)
class ForwardedCredentials:
    """The credentials a service received from its caller (spec §6.1): the
    session and the proof, as they came (`Authorization: DPoP <token>` and
    `DPoP: <proof>`). Forwarded with the service's own signed call, and
    accepted for 60 s after the caller signed them."""

    token: str = field(repr=False)
    proof: str = field(repr=False)

    @classmethod
    def from_headers(cls, headers: Mapping[str, str]) -> ForwardedCredentials:
        """The caller's credentials from the headers of the request being handled."""
        lower = {name.lower(): value for name, value in headers.items()}
        scheme, _, token = lower.get("authorization", "").partition(" ")
        proof = lower.get("dpop", "")
        if scheme != "DPoP" or not token or not proof:
            raise ValueError("the request carries no DPoP session and proof to forward")
        return cls(token, proof)


@dataclass(frozen=True)
class SessionRequest:
    """Which session a request is signed with. What the session may do is its
    credential's: the scopes the STS reads at exchange."""

    #: The org to act in (people, user API keys, machines); an org API key acts
    #: in its own.
    org_id: str | None = None
    #: A grant this client is the actor of: the session is then its subject's,
    #: for one service (`audience`, a service name), exchanged with this
    #: client's own session in the grant's org (`org_id` is ignored).
    grant: GrantReference | None = None
    audience: str | None = None

    def cache_key(self) -> tuple[str | None, ...]:
        if self.grant is not None:
            return ("grant", self.grant.id, self.audience)
        return ("org", self.org_id)


def session_claims(token: str) -> dict[str, Any]:
    """A JWT's claims, read without verifying them."""
    payload = token.split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    if not isinstance(claims, dict):
        raise ValueError("the token's payload is not an object")
    return claims


def error_of(response: httpx2.Response) -> dict[str, Any]:
    """An answer's `{ error, error_description }`, or `{}` when it is not JSON."""
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


class ProofAuth(httpx2.Auth):
    """Signs a request with a proof made with the server's nonce and no session:
    the token endpoint's calls. The nonce is learnt from the server's
    `DPoP-Nonce`, per origin, and the request is sent again once when the
    server asks for a new one (`use_dpop_nonce`)."""

    requires_request_body = True
    requires_response_body = True

    def __init__(self, user: UserClient) -> None:
        self._user = user

    def auth_flow(
        self, request: httpx2.Request
    ) -> Generator[httpx2.Request, httpx2.Response, None]:
        url = str(request.url)
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        nonces = self._user.nonces
        # Two attempts at most: the first may only teach us the server's nonce.
        for attempt in range(2):
            request.headers["DPoP"] = self._user.key.proof(
                request.method, url, request.content, nonce=nonces.get(origin)
            )
            response = yield request
            server_nonce = response.headers.get("DPoP-Nonce")
            if server_nonce:
                nonces[origin] = server_nonce
            retry = (
                attempt == 0
                and response.status_code == 400
                and server_nonce
                and error_of(response).get("error") == "use_dpop_nonce"
            )
            if not retry:
                return


class UserClient:
    """The DPoP key, the sessions it holds and the STS exchange.

    - `sts_origin`: `https://sts.us.stg.api.olyzon.ai`.
    - `get_clerk_token`: a Clerk credential, read again at every exchange.
    - `refresh_refused_token`: when the STS refuses the credential
      (`invalid_grant`: rotated, expired or revoked, which the STS cannot tell
      apart), read it again and, if that gives another token, exchange once
      more; a second refusal is raised, and so is the first when the token is
      the same. `get_clerk_token` is then called with `refresh` (`False`, then
      `True` for that read); otherwise with no argument.
    - `key`: the DPoP key. Default: one of its own, made when first used.
    - `refresh_margin`: sessions closer than this to expiry (seconds) are renewed.
    - `transport`, `async_transport`: httpx2's, for every request (tests, proxies).
    """

    def __init__(
        self,
        sts_origin: str,
        get_clerk_token: ClerkTokenSource | Callable[..., Any],
        *,
        refresh_refused_token: bool = False,
        key: DpopKey | None = None,
        refresh_margin: float = 60.0,
        transport: httpx2.BaseTransport | None = None,
        async_transport: httpx2.AsyncBaseTransport | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._key = key
        self._sts_origin = sts_origin
        #: The last nonce each origin sent: the next proof to it carries it.
        self.nonces: dict[str, str] = {}
        self._token_url = f"{sts_origin.rstrip('/')}/oauth/token"
        self._get_clerk_token: Callable[..., Any] = get_clerk_token
        self._refresh_refused_token = refresh_refused_token
        self._margin = refresh_margin
        self._transport = transport
        self._async_transport = async_transport
        self._timeout = timeout
        self._sessions: dict[tuple[str | None, ...], Session] = {}
        self._locks: dict[tuple[str | None, ...], threading.Lock] = {}
        self._async_locks: dict[tuple[str | None, ...], anyio.Lock] = {}
        self._guard = threading.Lock()
        self._http: httpx2.Client | None = None
        self._async_http: httpx2.AsyncClient | None = None

    @property
    def key(self) -> DpopKey:
        """The client's DPoP key: one per client, never written anywhere. Made when
        first used, not with the client: a client made before a memory snapshot (at
        import, on AgentCore Runtime V2) still has a key of its own in each session
        restored from it."""
        with self._guard:
            if self._key is None:
                self._key = DpopKey()
            return self._key

    def on_key(
        self,
        key: DpopKey,
        *,
        http: httpx2.Client | None = None,
        async_http: httpx2.AsyncClient | None = None,
    ) -> UserClient:
        """This client's credential on another key, with sessions of its own, sent
        through the HTTP client given: this one's, which closes it."""
        user = UserClient(
            self._sts_origin,
            self._get_clerk_token,
            refresh_refused_token=self._refresh_refused_token,
            key=key,
            refresh_margin=self._margin,
        )
        user._http, user._async_http = http, async_http
        return user

    # The HTTP clients every request of this user goes through, made when first
    # needed. No proxy or certificate settings are read from the environment,
    # but by a client with handed sessions.
    _trust_env = False

    @property
    def http(self) -> httpx2.Client:
        with self._guard:
            if self._http is None:
                self._http = httpx2.Client(
                    transport=self._transport, trust_env=self._trust_env, timeout=self._timeout
                )
            return self._http

    @property
    def async_http(self) -> httpx2.AsyncClient:
        with self._guard:
            if self._async_http is None:
                self._async_http = httpx2.AsyncClient(
                    transport=self._async_transport,
                    trust_env=self._trust_env,
                    timeout=self._timeout,
                )
            return self._async_http

    def close(self) -> None:
        if self._http is not None:
            self._http.close()

    async def aclose(self) -> None:
        if self._async_http is not None:
            await self._async_http.aclose()

    def clear(self) -> None:
        """Forgets every session (sign-out)."""
        self._sessions.clear()

    def _fresh(self, key: tuple[str | None, ...]) -> Session | None:
        session = self._sessions.get(key)
        if session is not None and session.expires_at - time.time() > self._margin:
            return session
        return None

    # Sessions: cached per org, or per grant and service; exchanged
    # once at a time per key. A failed exchange is not cached: the next call
    # tries again.

    def get_session(self, request: SessionRequest | None = None) -> Session:
        """The session for `request`: cached, exchanged at the STS when missing or
        about to expire."""
        request = request or SessionRequest()
        key = request.cache_key()
        with self._guard:
            lock = self._locks.setdefault(key, threading.Lock())
        with lock:
            session = self._fresh(key)
            if session is None:
                session = self._exchange(request)
                self._sessions[key] = session
            return session

    async def aget_session(self, request: SessionRequest | None = None) -> Session:
        """`get_session`, for `AsyncClient`."""
        request = request or SessionRequest()
        key = request.cache_key()
        with self._guard:
            lock = self._async_locks.setdefault(key, anyio.Lock())
        async with lock:
            session = self._fresh(key)
            if session is None:
                session = await self._aexchange(request)
                self._sessions[key] = session
            return session

    # A rotated M2M token: refused by the STS (not by a local check), read again
    # with `refresh=True`, and exchanged once more only if it changed: the same
    # token would be refused again.

    def _refreshes(self, request: SessionRequest, error: StsError) -> bool:
        return (
            self._refresh_refused_token
            and request.grant is None
            and error.code == "invalid_grant"
            and error.status is not None
        )

    def _exchange(self, request: SessionRequest) -> Session:
        form = self._form(request)
        try:
            return self._token(form)
        except StsError as error:
            if not self._refreshes(request, error):
                raise
            fresh = self._form(request, refresh=True)
            if fresh["subject_token"] == form["subject_token"]:
                raise
        return self._token(fresh)

    async def _aexchange(self, request: SessionRequest) -> Session:
        form = await self._aform(request)
        try:
            return await self._atoken(form)
        except StsError as error:
            if not self._refreshes(request, error):
                raise
            fresh = await self._aform(request, refresh=True)
            if fresh["subject_token"] == form["subject_token"]:
                raise
        return await self._atoken(fresh)

    def _read_token(self, refresh: bool) -> Any:
        if self._refresh_refused_token:
            return self._get_clerk_token(refresh=refresh)
        return self._get_clerk_token()

    def _form(self, request: SessionRequest, *, refresh: bool = False) -> dict[str, str]:
        if request.grant is not None:
            actor = self.get_session(SessionRequest(org_id=request.grant.org))
            return _grant_form(request, actor.token)
        token = self._read_token(refresh)
        if inspect.isawaitable(token):
            # Not awaited: close it, so that Python does not warn it never was.
            close = getattr(token, "close", None)
            if close is not None:
                close()
            raise TypeError("the credential is a coroutine function: use AsyncClient")
        return _clerk_form(request, token)

    async def _aform(self, request: SessionRequest, *, refresh: bool = False) -> dict[str, str]:
        if request.grant is not None:
            actor = await self.aget_session(SessionRequest(org_id=request.grant.org))
            return _grant_form(request, actor.token)
        token = self._read_token(refresh)
        if inspect.isawaitable(token):
            token = await token
        return _clerk_form(request, token)

    # `POST /oauth/token`: a session bound to this client's key.

    def _token(self, form: dict[str, str]) -> Session:
        response = self.http.post(
            self._token_url,
            content=urlencode(form).encode("ascii"),
            headers=_FORM,
            auth=ProofAuth(self),
        )
        return self._session_of(response)

    async def _atoken(self, form: dict[str, str]) -> Session:
        response = await self.async_http.post(
            self._token_url,
            content=urlencode(form).encode("ascii"),
            headers=_FORM,
            auth=ProofAuth(self),
        )
        return self._session_of(response)

    def _session_of(self, response: httpx2.Response) -> Session:
        if not response.is_success:
            error = error_of(response)
            code = error.get("error")
            description = error.get("error_description")
            region = error.get("region")
            raise StsError(
                code if isinstance(code, str) else "server_error",
                description
                if isinstance(description, str)
                else f"the STS answered {response.status_code}",
                response.status_code,
                region=region if isinstance(region, str) else None,
            )
        result = response.json()
        token = result["access_token"]
        claims = session_claims(token)
        cnf = claims.get("cnf")
        if not isinstance(cnf, dict) or cnf.get("jkt") != self.key.jkt:
            raise StsError("invalid_grant", "the session is not bound to this client's key")
        return Session(token, claims, time.time() + float(result["expires_in"]))


_FORM = {"Content-Type": "application/x-www-form-urlencoded"}


def _clerk_form(request: SessionRequest, subject_token: str | None) -> dict[str, str]:
    if not subject_token:
        raise StsError("invalid_grant", "not signed in")
    form = {
        "grant_type": TOKEN_EXCHANGE_GRANT,
        "subject_token": subject_token,
        "subject_token_type": CLERK_TOKEN_TYPE,
        "requested_token_type": ACCESS_TOKEN_TYPE,
    }
    if request.org_id:
        form["org_id"] = request.org_id
    return form


def _grant_form(request: SessionRequest, actor_token: str) -> dict[str, str]:
    """The grant's actor is this client, with its own session in the grant's org."""
    assert request.grant is not None
    assert request.audience is not None
    return {
        "grant_type": TOKEN_EXCHANGE_GRANT,
        "subject_token": request.grant.id,
        "subject_token_type": GRANT_TOKEN_TYPE,
        "actor_token": actor_token,
        "actor_token_type": ACCESS_TOKEN_TYPE,
        "requested_token_type": ACCESS_TOKEN_TYPE,
        "audience": request.audience,
    }
