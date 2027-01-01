"""Studio token verification for the model service and the builder service.

Endpoint and socket code depend only on the ``TokenVerifier`` protocol.

Concurrency contract: the in-memory cache and single-flight map are safe only
because the service runs single-process (``model_service.py`` uses
``app.run(..., single_process=True)`` with the default single worker — the same
contract the module-global ``running_bots``/``trainings`` state relies on).

Never log a token or its hash at any level.
"""

import asyncio
import hashlib
import json
import re
import time
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
from typing import Any, Callable, Dict, Literal, Optional, Protocol, Sequence, Tuple

import aiohttp
import jwt
import structlog

from rasa.model_manager import studio_jwt_auth
from rasa.model_manager.config import (
    MODEL_SERVICE_TOKEN_AUDIENCE,
    STUDIO_AUTH_PATH,
    STUDIO_RELAY_TOKEN_AUDIENCE,
)
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()


class AuthenticationError(RasaException):
    """The token was definitively rejected. Maps to HTTP 401."""


class InvalidAudienceError(AuthenticationError):
    """The token is valid but was issued for another audience."""


class AuthUnavailableError(RasaException):
    """Verification could not be performed. Maps to HTTP 503. Never cached."""


class UpstreamUnreachableError(AuthUnavailableError):
    """Studio could not be reached, or is shedding load (timeout, 429, 5xx)."""


@dataclass(frozen=True)
class AuthenticatedUser:
    """The only session facts ever cached or attached to a request."""

    id: str
    role: Optional[str]
    global_permissions: Tuple[str, ...]
    expires_at: float
    """Session expiry as epoch seconds."""
    audiences: Optional[Tuple[str, ...]] = None
    """The audiences of a Studio access token; None for a session."""


class TokenVerifier(Protocol):
    """Verification seam. Endpoint and socket code only see this protocol."""

    async def verify(self, token: str) -> AuthenticatedUser:
        """Return the token's user, or raise a typed auth error."""
        ...

    async def close(self) -> None:
        """Release any held resources (HTTP sessions)."""
        ...


# better-auth session tokens are short URL-safe strings. Anything outside this
# shape cannot be a valid token, so it is rejected locally without spending
# Studio's per-IP introspection rate-limit budget on it.
_PLAUSIBLE_TOKEN_SHAPE = re.compile(r"^[A-Za-z0-9._~+/=-]{16,512}\Z")

GET_SESSION_PATH = f"{STUDIO_AUTH_PATH}/get-session?disableRefresh=true"
INTROSPECTION_TIMEOUT = aiohttp.ClientTimeout(total=3, sock_connect=1)
MAX_CONCURRENT_INTROSPECTIONS = 8

POSITIVE_CACHE_TTL_SECONDS = 30.0
POSITIVE_CACHE_MAX_ENTRIES = 1024
STALE_GRACE_SECONDS = 120.0
UNAVAILABLE_LATCH_SECONDS = 1.5
MODEL_SERVICE_AUTH_POLICY_SLOT = "auth_policy"


def bearer_token(header: Optional[str]) -> Optional[str]:
    """Return the token of a Bearer Authorization header, or None."""
    if not header:
        return None
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def is_plausible_session_token(token: str) -> bool:
    """Cheap local pre-check rejecting structurally-impossible bearer values."""
    return bool(_PLAUSIBLE_TOKEN_SHAPE.match(token))


def parse_session_payload(payload: Dict[str, Any]) -> AuthenticatedUser:
    """Map a better-auth ``get-session`` body onto ``AuthenticatedUser``.

    Raises ``ValueError`` on schema mismatch — callers treat that as an
    upstream fault (503), never as a rejection. A ``null`` role is a valid
    session (Studio's ``customSession`` can derive a null role).
    """
    user = payload.get("user")
    session = payload.get("session")
    if not isinstance(user, dict) or not isinstance(session, dict):
        raise ValueError("Expected 'user' and 'session' objects in response.")

    user_id = user.get("id")
    if not isinstance(user_id, str) or not user_id:
        raise ValueError("Expected a non-empty string 'user.id'.")

    role = user.get("role")
    if role is not None and not isinstance(role, str):
        raise ValueError("Expected 'user.role' to be a string or null.")

    permissions = user.get("globalPermissions")
    if permissions is None:
        permissions = []
    if not isinstance(permissions, list) or not all(
        isinstance(permission, str) for permission in permissions
    ):
        raise ValueError("Expected 'user.globalPermissions' to be a list of strings.")

    return AuthenticatedUser(
        id=user_id,
        role=role,
        global_permissions=tuple(permissions),
        expires_at=_parse_expires_at(session.get("expiresAt")),
    )


def _parse_expires_at(value: Any) -> float:
    if not isinstance(value, str):
        raise ValueError("Expected 'session.expiresAt' to be an ISO date string.")
    try:
        return datetime.fromisoformat(value).timestamp()
    except ValueError as error:
        raise ValueError("Could not parse 'session.expiresAt'.") from error


@dataclass
class _CacheEntry:
    user: AuthenticatedUser
    fresh_until: float
    """Monotonic deadline for serving without re-introspection."""
    stale_until: float
    """Monotonic deadline for serving during upstream unavailability only."""


class SessionIntrospectionVerifier:
    """Verifies session tokens by introspecting Studio's better-auth backend.

    Response classification (spec SWI-1437):
      - 200 with a valid session schema -> authenticated
      - 200 with body ``null``          -> AuthenticationError (401)
      - timeout / connection failure / 429 / 5xx -> UpstreamUnreachableError
        (503), never cached, arms the unavailability latch
      - redirect / other non-200 / malformed JSON / non-JSON content type /
        schema mismatch                 -> AuthUnavailableError (503), never
        cached, latch untouched
    """

    def __init__(
        self,
        studio_auth_url: str,
        monotonic_clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], float] = time.time,
    ) -> None:
        self._get_session_url = f"{studio_auth_url.rstrip('/')}{GET_SESSION_PATH}"
        self._monotonic = monotonic_clock
        self._wall = wall_clock
        self._http: Optional[aiohttp.ClientSession] = None
        self._introspection_slots = asyncio.Semaphore(MAX_CONCURRENT_INTROSPECTIONS)
        self._cache: "OrderedDict[str, _CacheEntry]" = OrderedDict()
        self._in_flight: "Dict[str, asyncio.Task[AuthenticatedUser]]" = {}
        self._upstream_unavailable_until = 0.0

    async def verify(self, token: str) -> AuthenticatedUser:
        """Return the session's user or raise a typed auth error."""
        if not is_plausible_session_token(token):
            raise AuthenticationError("Malformed bearer token.")

        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

        fresh = self._fresh_cache_entry(token_hash)
        if fresh is not None:
            return fresh.user

        # Shielded so that cancelling one caller leaves the lookup, and the
        # other callers waiting on it, unaffected.
        return await asyncio.shield(self._shared_lookup(token, token_hash))

    async def close(self) -> None:
        """Close the shared HTTP session."""
        if self._http is not None and not self._http.closed:
            await self._http.close()

    def _shared_lookup(
        self, token: str, token_hash: str
    ) -> "asyncio.Task[AuthenticatedUser]":
        """Return the in-flight lookup for this token, starting one if needed.

        It runs as its own task so no caller owns it: whoever arrives first
        starts it, and a caller going away leaves it running for the rest.
        """
        in_flight = self._in_flight.get(token_hash)
        if in_flight is not None:
            return in_flight

        lookup = asyncio.create_task(self._verify_uncached(token, token_hash))
        self._in_flight[token_hash] = lookup
        lookup.add_done_callback(
            lambda finished: self._release_lookup(token_hash, finished)
        )
        return lookup

    def _release_lookup(
        self, token_hash: str, lookup: "asyncio.Task[AuthenticatedUser]"
    ) -> None:
        """Evict a finished lookup and mark its failure as retrieved.

        A lingering entry would pin one result, or one failure, for every later
        request. If every caller was cancelled, nothing retrieves the exception
        and it warns on garbage collection.
        """
        if self._in_flight.get(token_hash) is lookup:
            del self._in_flight[token_hash]
        if not lookup.cancelled():
            lookup.exception()

    async def _verify_uncached(self, token: str, token_hash: str) -> AuthenticatedUser:
        if self._monotonic() < self._upstream_unavailable_until:
            return self._stale_user_or_unavailable(token_hash)

        try:
            user = await self._introspect(token)
        except UpstreamUnreachableError:
            self._upstream_unavailable_until = (
                self._monotonic() + UNAVAILABLE_LATCH_SECONDS
            )
            return self._stale_user_or_unavailable(token_hash)
        except AuthUnavailableError:
            # Not a signal about Studio's load, so the latch stays untouched.
            return self._stale_user_or_unavailable(token_hash)
        except AuthenticationError:
            # Definitive rejection invalidates any stale entry immediately.
            self._cache.pop(token_hash, None)
            raise

        self._cache_positive(token_hash, user)
        return user

    def _fresh_cache_entry(self, token_hash: str) -> Optional[_CacheEntry]:
        entry = self._cache.get(token_hash)
        if entry is None:
            return None
        if self._monotonic() >= entry.fresh_until:
            return None  # kept (not evicted) for the stale-serving window
        if self._wall() >= entry.user.expires_at:
            self._cache.pop(token_hash, None)
            return None
        self._cache.move_to_end(token_hash)
        return entry

    def _stale_user_or_unavailable(self, token_hash: str) -> AuthenticatedUser:
        entry = self._cache.get(token_hash)
        if (
            entry is not None
            and self._monotonic() < entry.stale_until
            and self._wall() < entry.user.expires_at
        ):
            structlogger.warning(
                "model_api.auth.serving_stale_verification",
                user_id=entry.user.id,
                event_info=(
                    "Studio introspection is unavailable; serving a cached "
                    "positive verification within the grace window."
                ),
            )
            return entry.user
        raise AuthUnavailableError("Session introspection is unavailable.")

    def _cache_positive(self, token_hash: str, user: AuthenticatedUser) -> None:
        remaining = user.expires_at - self._wall()
        if remaining <= 0:
            return
        fresh_until = self._monotonic() + min(POSITIVE_CACHE_TTL_SECONDS, remaining)
        self._cache[token_hash] = _CacheEntry(
            user=user,
            fresh_until=fresh_until,
            stale_until=fresh_until + STALE_GRACE_SECONDS,
        )
        self._cache.move_to_end(token_hash)
        while len(self._cache) > POSITIVE_CACHE_MAX_ENTRIES:
            self._cache.popitem(last=False)

    async def _introspect(self, token: str) -> AuthenticatedUser:
        try:
            async with self._introspection_slots:
                async with self._http_session().get(
                    self._get_session_url,
                    headers={"Authorization": f"Bearer {token}"},
                    allow_redirects=False,
                ) as upstream:
                    if upstream.status != HTTPStatus.OK:
                        raise self._unavailable_for_status(upstream.status)
                    payload = await upstream.json()
        except AuthUnavailableError:
            raise
        except aiohttp.ContentTypeError as error:
            raise AuthUnavailableError(
                "Session introspection did not return JSON."
            ) from error
        except ValueError as error:
            # json.JSONDecodeError subclasses ValueError.
            raise AuthUnavailableError(
                "Session introspection returned malformed JSON."
            ) from error
        except (aiohttp.ClientError, asyncio.TimeoutError) as error:
            raise UpstreamUnreachableError("Session introspection failed.") from error

        if payload is None:
            # better-auth returns `200 null` for invalid/expired tokens.
            raise AuthenticationError("No active session for this token.")

        try:
            user = parse_session_payload(payload)
        except ValueError as error:
            raise AuthUnavailableError(
                "Session introspection response did not match the expected schema."
            ) from error

        if user.expires_at <= self._wall():
            raise AuthenticationError("Session is expired.")
        return user

    @staticmethod
    def _unavailable_for_status(status: int) -> AuthUnavailableError:
        """Classify a non-200 introspection status.

        429 and 5xx mean Studio is struggling and further calls should back off.
        Anything else is a deployment or routing fault (wrong URL, redirect to a
        login page) that says nothing about its load.
        """
        message = f"Session introspection returned HTTP {status}."
        if (
            status == HTTPStatus.TOO_MANY_REQUESTS
            or status >= HTTPStatus.INTERNAL_SERVER_ERROR
        ):
            return UpstreamUnreachableError(message)
        return AuthUnavailableError(message)

    def _http_session(self) -> aiohttp.ClientSession:
        # Created lazily so the session binds to the running event loop.
        if self._http is None or self._http.closed:
            self._http = aiohttp.ClientSession(
                timeout=INTROSPECTION_TIMEOUT,
                connector=aiohttp.TCPConnector(limit=MAX_CONCURRENT_INTROSPECTIONS),
            )
        return self._http


class KeycloakTokenVerifier:
    """Pre-SWI-1500 Keycloak socket auth: studio_jwt_auth reused unchanged."""

    async def verify(self, token: str) -> AuthenticatedUser:
        """Return the token's user, or raise a typed auth error."""
        # Key availability is checked first so "Keycloak down" surfaces as
        # AuthUnavailableError (socket `auth_unavailable`, fail closed) — the
        # module folds key-fetch failure and bad tokens into one exception type.
        public_key = await asyncio.to_thread(
            studio_jwt_auth.get_public_key_from_keycloak
        )
        if public_key is None:
            raise AuthUnavailableError("Failed to fetch public key from keycloak.")
        try:
            claims = await asyncio.to_thread(
                studio_jwt_auth.authenticate_user_to_service, token
            )
        except studio_jwt_auth.UserToServiceAuthenticationError as error:
            raise AuthenticationError(error.message) from error
        try:
            return AuthenticatedUser(
                id=claims["sub"],
                role=None,
                global_permissions=(),
                expires_at=claims["exp"],
            )
        except KeyError as error:
            raise AuthenticationError(f"Token is missing claim {error}.") from error

    async def close(self) -> None:
        """Release held resources — none: the module uses per-call requests."""


STUDIO_TOKEN_ALGORITHM = "RS256"
STUDIO_TOKEN_REQUIRED_CLAIMS = ["iss", "aud", "exp", "sub"]
JWKS_FETCH_TIMEOUT_SECONDS = 3
STUDIO_CLOCK_SKEW_LEEWAY_SECONDS = 30
_ACCESS_TOKEN_TYPES = frozenset({"at+jwt", "application/at+jwt"})


def is_studio_access_token(token: str) -> bool:
    """Return whether the token's JWT header marks an RFC 9068 access token."""
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError:
        return False
    return _is_access_token_header(header)


def _is_access_token_header(header: Dict[str, Any]) -> bool:
    token_type = header.get("typ")
    return isinstance(token_type, str) and token_type.lower() in _ACCESS_TOKEN_TYPES


class StudioTokenVerifier:
    """Verifies the access tokens that Studio signs with the keys of its JWK Set.

    It accepts a token for any of its audiences. Which audience may call which
    route is the route gate's decision.
    """

    def __init__(
        self, issuer: str, audiences: Sequence[str], jwks_client: jwt.PyJWKClient
    ) -> None:
        """Create a check for tokens from one issuer, for any of ``audiences``."""
        self._issuer = issuer
        self._audiences = list(audiences)
        self._jwks_client = jwks_client

    async def verify(self, token: str) -> AuthenticatedUser:
        """Return the token's client, or raise a typed auth error.

        Raises:
            AuthenticationError: The token is malformed, not an RS256 access
                token, signed by an unknown key, or has bad claims.
            AuthUnavailableError: Studio's JWK Set could not be fetched.
        """
        key_id = _access_token_key_id(token)
        signing_key = await self._signing_key(key_id)
        try:
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=[STUDIO_TOKEN_ALGORITHM],
                audience=self._audiences,
                issuer=self._issuer,
                leeway=STUDIO_CLOCK_SKEW_LEEWAY_SECONDS,
                options={"require": STUDIO_TOKEN_REQUIRED_CLAIMS},
            )
        except jwt.PyJWTError as error:
            raise AuthenticationError("Invalid Studio access token.") from error
        return AuthenticatedUser(
            id=claims["sub"],
            audiences=_claim_audiences(claims["aud"]),
            role=None,
            global_permissions=(),
            expires_at=float(claims["exp"]),
        )

    async def _signing_key(self, key_id: str) -> jwt.PyJWK:
        """Return the key with ``key_id`` from Studio's JWK Set.

        Raises:
            AuthenticationError: The JWK Set has no signing key with this id.
            AuthUnavailableError: The JWK Set could not be fetched.
        """
        try:
            # PyJWKClient fetches with blocking urllib.
            return await asyncio.to_thread(self._jwks_client.get_signing_key, key_id)
        except (
            jwt.PyJWKClientConnectionError,
            jwt.PyJWKSetError,
            json.JSONDecodeError,
        ) as error:
            structlogger.error(
                "studio_token.jwks_unavailable",
                jwks_url=self._jwks_client.uri,
                error_type=type(error).__name__,
            )
            raise AuthUnavailableError("Studio's JWK Set is unavailable.") from error
        except jwt.PyJWKClientError as error:
            raise AuthenticationError("Unknown Studio signing key.") from error

    async def close(self) -> None:
        """Release held resources — none: the JWK client opens a request per fetch."""


def _access_token_key_id(token: str) -> str:
    """Check the header locally, so a bad token never costs a JWK Set fetch."""
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as error:
        raise AuthenticationError("Malformed Studio access token.") from error
    if header.get("alg") != STUDIO_TOKEN_ALGORITHM:
        raise AuthenticationError("Unsupported Studio access token algorithm.")
    if not _is_access_token_header(header):
        raise AuthenticationError("Token is not an access token.")
    key_id = header.get("kid")
    if not isinstance(key_id, str) or not key_id:
        raise AuthenticationError("Studio access token has no key id.")
    return key_id


def _claim_audiences(audience_claim: Any) -> Tuple[str, ...]:
    if isinstance(audience_claim, str):
        return (audience_claim,)
    return tuple(audience_claim)


def studio_token_verifier(
    issuer: str, jwks_url: str, audiences: Sequence[str]
) -> StudioTokenVerifier:
    """Build the access-token check over Studio's JWK Set at ``jwks_url``."""
    # Cached keys never expire, so a Studio outage does not stop known keys.
    jwks_client = jwt.PyJWKClient(
        jwks_url, cache_keys=True, timeout=JWKS_FETCH_TIMEOUT_SECONDS
    )
    return StudioTokenVerifier(issuer, audiences, jwks_client)


@dataclass(frozen=True)
class AuthPolicy:
    """Resolved once at startup; the mode never changes at runtime.

    ``rest_verifier=None`` means REST is open — in production only the
    keycloak-legacy branch of ``resolve_auth_policy`` builds that.
    ``socket_verifier=None`` means the service has no sockets.
    """

    mode: Literal["studio", "keycloak-legacy"]
    rest_verifier: Optional[TokenVerifier]
    socket_verifier: Optional[TokenVerifier]
    token_audience: Optional[str] = None
    """The access-token audience that every protected route accepts."""

    async def verify_bearer_token(
        self, token: str, extra_audiences: Sequence[str] = ()
    ) -> AuthenticatedUser:
        """Verify a bearer token and check that it was issued for this service.

        A session has no audience, and the session bridge accepts it everywhere.

        Args:
            token: The token from an ``Authorization: Bearer`` header.
            extra_audiences: Access-token audiences accepted besides
                ``token_audience``.

        Returns:
            The token's user.

        Raises:
            AuthenticationError: The token is invalid. ``InvalidAudienceError``
                when it was issued for another audience.
            AuthUnavailableError: The token could not be checked.
            ValueError: REST is open, so the policy has no token check.
        """
        if self.rest_verifier is None:
            raise ValueError("This auth policy has no bearer token check.")
        user = await self.rest_verifier.verify(token)
        accepted_audiences = {self.token_audience, *extra_audiences}
        if user.audiences is not None and accepted_audiences.isdisjoint(user.audiences):
            raise InvalidAudienceError("The token was issued for another audience.")
        return user


class StudioTokenOrSessionVerifier:
    """Sends Studio access tokens to the token check, other tokens to the session.

    A migration shim, like the keycloak-legacy mode: Studio's web client still
    calls the model service's REST routes with session tokens. Remove it, and
    send every REST token to the access-token check, once Studio's web client
    sends all model service calls through Studio's backend proxy.
    """

    def __init__(
        self, token_verifier: TokenVerifier, session_verifier: TokenVerifier
    ) -> None:
        """Create the bridge over the access-token check and the session check."""
        self._token_verifier = token_verifier
        self._session_verifier = session_verifier

    async def verify(self, token: str) -> AuthenticatedUser:
        """Return the token's user from the check that matches its kind."""
        if is_studio_access_token(token):
            return await self._token_verifier.verify(token)
        return await self._session_verifier.verify(token)

    async def close(self) -> None:
        """Close both checks."""
        await self._token_verifier.close()
        await self._session_verifier.close()


def resolve_auth_policy(
    studio_auth_url: Optional[str],
    keycloak_url: Optional[str],
    token_issuer: Optional[str],
    jwks_url: Optional[str],
) -> Optional[AuthPolicy]:
    """Pick the model service's auth mode from deployment config, once at startup.

    In Studio mode, REST accepts an access token or a session token, and
    sockets accept session tokens.
    """
    if studio_auth_url and token_issuer and jwks_url:
        if keycloak_url:
            structlogger.warning(
                "model_api.auth.keycloak_url_ignored",
                event_info=(
                    "Both STUDIO_AUTH_URL and KEYCLOAK_URL are set. Using "
                    "Studio auth; KEYCLOAK_URL is ignored."
                ),
            )
        token_verifier = studio_token_verifier(
            token_issuer,
            jwks_url,
            (MODEL_SERVICE_TOKEN_AUDIENCE, STUDIO_RELAY_TOKEN_AUDIENCE),
        )
        session_verifier = SessionIntrospectionVerifier(studio_auth_url)
        return AuthPolicy(
            "studio",
            rest_verifier=StudioTokenOrSessionVerifier(
                token_verifier, session_verifier
            ),
            socket_verifier=session_verifier,
            token_audience=MODEL_SERVICE_TOKEN_AUDIENCE,
        )

    if keycloak_url:
        structlogger.warning(
            "model_api.auth.keycloak_legacy_mode",
            event_info=(
                "KEYCLOAK_URL is set and STUDIO_AUTH_URL is not: running "
                "in Studio 1.x compatibility mode. Socket connections require "
                "a Keycloak token; REST endpoints are UNAUTHENTICATED in this "
                "mode."
            ),
        )
        return AuthPolicy(
            "keycloak-legacy",
            rest_verifier=None,
            # No constructor args: the restored module reads the env itself.
            socket_verifier=KeycloakTokenVerifier(),
        )

    return None


def policy_from_app(
    app: Any, policy_slot: str = MODEL_SERVICE_AUTH_POLICY_SLOT
) -> Optional[AuthPolicy]:
    """Read the auth policy that a service installed in its slot on the app.

    Each service keeps its policy in its own slot, because one app can serve
    both the model service and the builder.
    """
    return getattr(app.ctx, policy_slot, None)
