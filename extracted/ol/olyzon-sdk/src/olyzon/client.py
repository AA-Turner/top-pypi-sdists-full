"""`Client` and `AsyncClient`: every Olyzon API of this build, each call signed
for the same caller. Their configuration comes from arguments, `OLYZON_*`
variables and profiles (`_core/config.py`); their sessions from the STS
(`_core/session.py`). The TypeScript SDK's `client.ts`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

import httpx2

from ._core.config import (
    ClientConfig,
    ClientSettings,
    M2mTokenSource,
    clerk_token_source,
    missing_org,
    refreshes_refused_token,
    resolve_client_config,
)
from ._core.handed_sessions import HandedUserClient, ahand_sessions, hand_sessions
from ._core.session import (
    ClerkTokenSource,
    ForwardedCredentials,
    GrantReference,
    Session,
    SessionRequest,
    UserClient,
    session_claims,
)
from ._core.transport import AsyncTransport, CallScope, Scope, Transport
from ._generated import BUILD_ENVIRONMENT, LOCAL_PORTS, SERVICES, Apis, AsyncApis


class HasGrant(Protocol):
    """A grant as its actor keeps it: `GrantReference`, or the STS's `Grant`."""

    @property
    def id(self) -> str: ...
    @property
    def org(self) -> str: ...


def _configure(
    options: dict[str, Any],
    *,
    refresh_margin: float,
    timeout: float,
    transport: httpx2.BaseTransport | None = None,
    async_transport: httpx2.AsyncBaseTransport | None = None,
) -> tuple[ClientConfig, UserClient, Callable[[], CallScope], Scope]:
    """The configuration, the user client (the given one, or a new one for the
    credential), the scope of the client's own session and that of its APIs:
    the grant's, when one is set (`grant_id`, `OLYZON_GRANT_ID`), else its own."""
    config = resolve_client_config(
        services=SERVICES,
        local_ports=LOCAL_PORTS,
        default_environment=BUILD_ENVIRONMENT,
        **options,
    )
    if config.secret.kind == "user":
        user: UserClient = config.secret.value
    elif config.secret.kind == "sessions":
        user = HandedUserClient(
            config.secret.value,
            config.origins["sts"],
            transport=transport,
            async_transport=async_transport,
            timeout=timeout,
        )
    else:
        user = UserClient(
            config.origins["sts"],
            clerk_token_source(config.secret, config.sources["credential"]),
            refresh_refused_token=refreshes_refused_token(config.secret),
            refresh_margin=refresh_margin,
            transport=transport,
            async_transport=async_transport,
            timeout=timeout,
        )

    def own_scope() -> CallScope:
        error = missing_org(config)
        if error is not None:
            raise error
        return CallScope(org_id=config.org_id)

    if config.grant_id is not None and config.org_id is not None:
        grant = GrantReference(id=config.grant_id, org=config.org_id)
        return config, user, own_scope, CallScope(grant=grant)
    return config, user, own_scope, own_scope


def _org_of_session(token: str) -> str:
    """The org a session acts in, read without verifying it: the receiver verifies it."""
    org = session_claims(token).get("org")
    if not isinstance(org, str):
        raise TypeError("the caller's session has no org: nothing to act in")
    return org


class Client(Apis):
    """Every Olyzon API of this build.

    With no arguments, the client reads its credential, org, environment and
    region from `OLYZON_*` environment variables and the profile in
    `~/.config/olyzon`; any argument overrides them (spec §10.6). It holds the
    DPoP key, gets and renews the session at the STS, and signs every call;
    error answers are `ServiceError`s.

        olyzon = Client(region="us")
        me = olyzon.sts.get_caller_identity()

    - `api_key`: a Clerk API key, a user key with `org_id`, an org key without
      (it acts as its org).
    - `m2m_token`: a Clerk M2M token (`mt_…`), for a machine. A string is used
      as given, never renewed: mint it with an expiry where the machine's secret
      lives, and replace it before then. A function (`M2mTokenSource`,
      `def token(*, refresh: bool) -> str`) is called at every exchange, and once
      more with `refresh=True` when the STS refuses the token. Either way
      the SDK never takes a machine secret.
    - `get_clerk_token`: any Clerk credential (desktop apps' OAuth tokens), read
      at every exchange.
    - `user`: an existing `UserClient`, to share its DPoP key and sessions.
    - `sessions`: a grant's sessions, as `hand_sessions` gave them to the service
      that started this process: the client's APIs are the grant's subject's, in
      the grant's org (whatever `org_id` says), for the services handed and until
      those sessions end.
    - `org_id`: the org to act in. What the session may do is its credential's:
      the scopes the STS reads at exchange.
    - `grant_id`: a grant this client is the actor of (`grt_…`), in the org
      `org_id` names: the client's APIs are then its subject's, as
      `with_grant` gives them, for a process that does one grant's work (a
      scheduled job). Only its actor exchanges it: a registered service or
      agent, signed in with its M2M token.
    - `environment`: `local`, `stg` or `prod` (default: the build's);
      `region`: `us` or `eu`, required for `stg` and `prod`.
    - `profile`: the profile of the config and credentials files (default:
      `default`); `endpoints`: an origin per API, over everything else.
    - `from_environment=False`: read no environment variable and no file.
    - `refresh_margin`: sessions closer than this to expiry (seconds) are
      renewed; `timeout`: of every request (seconds); `transport`: httpx2's
      (tests, proxies).
    """

    #: The DPoP key, the STS exchange and the session cache.
    user: UserClient
    #: The resolved settings and where each came from, without the credential.
    config: ClientSettings

    def __init__(
        self,
        *,
        api_key: str | None = None,
        m2m_token: str | M2mTokenSource | None = None,
        get_clerk_token: Callable[[], str | None] | None = None,
        user: UserClient | None = None,
        sessions: str | None = None,
        org_id: str | None = None,
        grant_id: str | None = None,
        environment: str | None = None,
        region: str | None = None,
        profile: str | None = None,
        endpoints: Mapping[str, str | None] | None = None,
        from_environment: bool = True,
        refresh_margin: float = 60.0,
        timeout: float = 30.0,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        config, self.user, self._own_scope, apis = _configure(
            {
                "api_key": api_key,
                "m2m_token": m2m_token,
                "get_clerk_token": get_clerk_token,
                "user": user,
                "sessions": sessions,
                "org_id": org_id,
                "grant_id": grant_id,
                "environment": environment,
                "region": region,
                "profile": profile,
                "endpoints": endpoints,
                "from_environment": from_environment,
            },
            refresh_margin=refresh_margin,
            timeout=timeout,
            transport=transport,
        )
        self.config = config.settings()
        self._owns_user = user is None
        super().__init__(self._transports(apis))

    def _transports(self, scope: Scope) -> Callable[[str], Transport]:
        origins = self.config.origins
        return lambda service: Transport(self.user, scope, service, origins[service])

    @property
    def org_id(self) -> str | None:
        """The org the client acts in."""
        return self.config.org_id

    def session(self) -> Session:
        """The Olyzon session the client's own calls are signed with. With a
        grant, the actor's own session in the grant's org: each API's calls are
        signed with a session of the grant's subject, exchanged with it."""
        scope = self._own_scope()
        return self.user.get_session(SessionRequest(org_id=scope.org_id))

    def on_behalf_of(self, caller: ForwardedCredentials) -> Apis:
        """The APIs, called for the caller of a request this service is handling
        (spec §6.1): `caller` is the session and proof it received
        (`ForwardedCredentials.from_headers(request.headers)`). Each call is
        signed with this client's session in the caller's org and carries the
        caller's credentials, which the receiver accepts for 60 s after the
        caller signed them. For Olyzon services, whose machine is named after
        their entry in the registry: receivers refuse anyone else."""
        scope = CallScope(org_id=_org_of_session(caller.token), forward=caller)
        return Apis(self._transports(scope))

    def with_grant(self, grant: HasGrant) -> Apis:
        """The APIs, called as the subject of a grant this client is the actor of
        (spec §6.3), for work that runs without its subject (scheduled jobs).
        Each API gets its own 5-minute session, exchanged with this client's
        session in the grant's org; the exchange fails once the grant is revoked
        or expired, or its subject is no longer a member."""
        reference = GrantReference(id=grant.id, org=grant.org)
        return Apis(self._transports(CallScope(grant=reference)))

    def hand_sessions(self, grant: HasGrant, services: Sequence[str]) -> str:
        """Sessions of a grant this client is the actor of, for a process this
        service starts and does not trust with its own credential (a script in a
        sandbox): one per service of `services` (registry names, of the grant's
        audience), bound to a key made for that process. Give it the answer as
        `OLYZON_SESSIONS`, or as its client's `sessions`, with the environment and
        region, whichever SDK it uses: it calls those services as the grant's
        subject until the sessions end, 5 minutes at most and never after the
        grant, and can renew none. The answer is a secret: never log it. Revoking
        the grant doesn't end sessions already handed: a short `expires_at` does."""
        return hand_sessions(self.user, GrantReference(id=grant.id, org=grant.org), services)

    def in_org(self, org_id: str) -> Apis:
        """The APIs, called as this client in another org: its own session there.
        For a service's machine acting on its own in each org it serves; not
        for calls made for a caller (`on_behalf_of`)."""
        return Apis(self._transports(CallScope(org_id=org_id)))

    def close(self) -> None:
        """Closes the HTTP connections, unless the user client was given."""
        if self._owns_user:
            self.user.close()

    def __enter__(self) -> Client:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class AsyncClient(AsyncApis):
    """`Client`, for asyncio and trio: every method of the APIs is a coroutine,
    `get_clerk_token` and `m2m_token` may be coroutine functions
    (`async def token(*, refresh: bool) -> str`), and `transport` is an
    `httpx2.AsyncBaseTransport`.

        async with AsyncClient(region="us") as olyzon:
            me = await olyzon.sts.get_caller_identity()
    """

    user: UserClient
    config: ClientSettings

    def __init__(
        self,
        *,
        api_key: str | None = None,
        m2m_token: str | M2mTokenSource | None = None,
        get_clerk_token: ClerkTokenSource | None = None,
        user: UserClient | None = None,
        sessions: str | None = None,
        org_id: str | None = None,
        grant_id: str | None = None,
        environment: str | None = None,
        region: str | None = None,
        profile: str | None = None,
        endpoints: Mapping[str, str | None] | None = None,
        from_environment: bool = True,
        refresh_margin: float = 60.0,
        timeout: float = 30.0,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        config, self.user, self._own_scope, apis = _configure(
            {
                "api_key": api_key,
                "m2m_token": m2m_token,
                "get_clerk_token": get_clerk_token,
                "user": user,
                "sessions": sessions,
                "org_id": org_id,
                "grant_id": grant_id,
                "environment": environment,
                "region": region,
                "profile": profile,
                "endpoints": endpoints,
                "from_environment": from_environment,
            },
            refresh_margin=refresh_margin,
            timeout=timeout,
            async_transport=transport,
        )
        self.config = config.settings()
        self._owns_user = user is None
        super().__init__(self._transports(apis))

    def _transports(self, scope: Scope) -> Callable[[str], AsyncTransport]:
        origins = self.config.origins
        return lambda service: AsyncTransport(self.user, scope, service, origins[service])

    @property
    def org_id(self) -> str | None:
        """The org the client acts in."""
        return self.config.org_id

    async def session(self) -> Session:
        """The Olyzon session the client's own calls are signed with."""
        scope = self._own_scope()
        return await self.user.aget_session(SessionRequest(org_id=scope.org_id))

    def on_behalf_of(self, caller: ForwardedCredentials) -> AsyncApis:
        """`Client.on_behalf_of`."""
        scope = CallScope(org_id=_org_of_session(caller.token), forward=caller)
        return AsyncApis(self._transports(scope))

    def with_grant(self, grant: HasGrant) -> AsyncApis:
        """`Client.with_grant`."""
        reference = GrantReference(id=grant.id, org=grant.org)
        return AsyncApis(self._transports(CallScope(grant=reference)))

    async def hand_sessions(self, grant: HasGrant, services: Sequence[str]) -> str:
        """`Client.hand_sessions`."""
        reference = GrantReference(id=grant.id, org=grant.org)
        return await ahand_sessions(self.user, reference, services)

    def in_org(self, org_id: str) -> AsyncApis:
        """`Client.in_org`."""
        return AsyncApis(self._transports(CallScope(org_id=org_id)))

    async def aclose(self) -> None:
        """Closes the HTTP connections, unless the user client was given."""
        if self._owns_user:
            await self.user.aclose()

    async def __aenter__(self) -> AsyncClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()
