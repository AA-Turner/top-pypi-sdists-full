import datetime
import json
import math
import threading
import time
import typing as t
from enum import Enum
from hashlib import blake2b
from urllib.parse import urljoin

import jwt
import requests
from jwt.algorithms import RSAAlgorithm
from pydantic import BaseModel, ValidationError

from taktile_auth._logging import get_logger
from taktile_auth._metrics import emit_metric
from taktile_auth._tracing import log_session_hop
from taktile_auth.counter import SharedCounter
from taktile_auth.exceptions import InvalidAuthException, TaktileAuthException
from taktile_auth.recursion import RecursionGate, RecursionMode
from taktile_auth.schemas.session import SessionState, parse_session_prefix
from taktile_auth.schemas.token import RequestableActor, TaktileIdToken
from taktile_auth.settings import settings
from taktile_auth.utils.cache import Cache

logger = get_logger()

ALGORITHM = "RS256"
PUBLIC_KEY_CACHE_KEY = "_jwks"
PUBLIC_KEY_REFRESH_MARKER = "_refresh:_jwks"
REFRESH_MARKER_PREFIX = "_refresh:"
API_KEY_USE_MARKER_PREFIX = "_use_report:"
API_KEY_USE_REPORT_INTERVAL_SECONDS = 60
# The use marker lives this much longer than the interval, and a put_marker answer later than this is dropped,
# so another client's next claim lands at least one interval after this client's POST.
API_KEY_USE_MARKER_CLAIM_ALLOWANCE_SECONDS = 5
API_KEY_USE_REPORT_MAX_PENDING = 100


def _get_auth_server_url(env: str) -> str:
    if env == "local":
        return "http://taktile-api.local.taktile.com:8000"
    if env == "prod":
        return "https://taktile-api.taktile.com"
    return f"https://taktile-api.{env}.taktile.com"


class RenewalOutcome(str, Enum):
    FRESH = "fresh"
    NOT_RENEWABLE = "not_renewable"
    RENEWED = "renewed"
    REFUSED = "refused"


class TokenRenewal(t.NamedTuple):
    outcome: RenewalOutcome
    token: t.Optional[str] = None


class AuthClient:
    class JWTResponseSuccess(BaseModel):
        token: str

    class JWTResponseAllowedFailure(BaseModel):
        """A failure which allows us to use the cache"""

        exception: t.Any

    class JWTResponseForbiddenFailure(BaseModel):
        """A failure which doesn't allow us to use the cache"""

        exception: t.Any

    class CacheResponse(BaseModel):
        """Response from the cache"""

        token: str
        is_in_speedup_window: bool

    def __init__(
        self,
        url: str = _get_auth_server_url(settings.ENV),
        cache: t.Optional[Cache] = None,
        cache_speedup_time: datetime.timedelta = datetime.timedelta(minutes=settings.CACHE_SPEEDUP_TIME_MINUTES),
        cache_fallback_time: datetime.timedelta = datetime.timedelta(minutes=settings.CACHE_FALLBACK_TIME_MINUTES),
        salt: t.Optional[str] = None,
        cert: t.Optional[t.Tuple[str, str]] = None,
        # PEP-295 recursion accounting. Explicit ``recursion_check_enabled``
        # gates the feature; defaults to off. When enabled, a
        # ``recursion_counter`` is mandatory — the gate has nowhere to
        # accumulate hops otherwise. ``recursion_mode`` controls whether
        # threshold crossings raise (``error``) or just emit metrics
        # (``warn``).
        recursion_check_enabled: bool = False,
        recursion_counter: t.Optional[SharedCounter] = None,
        recursion_mode: RecursionMode = settings.RECURSION_MODE,
        # PEP-76 scope narrowing: when set, every mint is downscoped to
        # this org/workspace. Cache keys do NOT include the scope, so a
        # scoped instance needs its own cache (realm) — never share one
        # across scopes.
        organization_id: t.Optional[str] = None,
        workspace_id: t.Optional[str] = None,
        # RFC 8707 resource indicator. When set, every mint asks for this
        # audience; like the scope above, cache keys do not include it.
        resource: t.Optional[str] = None,
        # Audiences this client will accept when validating a token. Matching
        # is exact: a value that is a prefix of another grants nothing.
        audiences: t.Optional[t.List[str]] = None,
        extend_on_use: bool = False,
        # Off by default. When on, a ``get_access`` served from the cache
        # reports use of the API key to taktile-api, at most once a minute
        # per key across the clients that share the cache, and waits for the
        # report at most ``API_KEY_USE_REPORT_BUDGET_SECONDS``. Exchanges by
        # ``renew_cached_token`` do not count as use whatever this is, so a
        # client that serves API keys from the cache needs this on to keep
        # their "Last used" advancing.
        report_api_key_use: bool = False,
    ) -> None:
        if extend_on_use and not callable(getattr(cache, "get_and_extend", None)):
            raise ValueError("extend_on_use needs a cache with a get_and_extend method")

        self.public_key_url = urljoin(url, ".well-known/jwks.json")
        self.access_token_url = urljoin(url, "api/v1/login/access-token")
        self._api_key_use_url = urljoin(url, "api/v1/login/api-key-use")
        self.cert = cert
        self._cache = cache
        self._cache_speedup_time = cache_speedup_time
        self._cache_fallback_time = cache_fallback_time
        self._salt = salt
        self._organization_id = organization_id
        self._workspace_id = workspace_id
        self._resource = resource
        self._audiences = list(audiences) if audiences else [settings.ENV]
        self._recursion_gate: t.Optional[RecursionGate] = None
        self._extend_on_use = extend_on_use
        self._api_key_use_report_enabled = report_api_key_use
        self._api_key_use_lock = threading.Lock()
        # Keyed by an unsalted hash of the API key, so clients with other salts share it; never by the API key.
        self._api_key_use_reserved_at: t.Dict[str, float] = {}
        self._api_key_use_pruned_at = -math.inf
        self._api_key_use_thread: t.Optional[threading.Thread] = None
        # Each pending key maps to its token and the monotonic time of the cache hit.
        self._api_key_use_pending: t.Dict[str, t.Tuple[str, float]] = {}
        self._api_key_use_worker_running = False
        self._api_key_use_session = requests.Session()

        if recursion_check_enabled and recursion_counter is None:
            # Miswired: feature flag flipped on but no counter to
            # accumulate hops in.
            logger.error(
                "recursion_check_enabled=True but no recursion_counter provided; PEP-295 hop counting disabled"
            )
        elif recursion_check_enabled:
            assert recursion_counter is not None  # narrows type for mypy
            self._recursion_gate = RecursionGate(counter=recursion_counter, mode=recursion_mode)

    def _extract_key(self, jwk: t.Any, kid: str) -> t.Any:
        for k in jwk["keys"]:
            if k["kid"] == kid:
                return RSAAlgorithm.from_jwk(k)
        raise InvalidAuthException("invalid-public-key")

    def get_public_key(
        self,
        *,
        key: t.Optional[str] = None,
        kid: str = "taktile-service",
    ) -> t.Any:
        jwks: t.Any = None

        if key is not None:
            return self._extract_key(json.loads(key), kid)

        if self._cache is not None:
            cached = self._cache.get(PUBLIC_KEY_CACHE_KEY)
            if cached:
                timestamp, jwks = json.loads(cached)
                insert_time = datetime.datetime.fromtimestamp(timestamp)
                if datetime.datetime.utcnow() < insert_time + datetime.timedelta(
                    minutes=settings.CACHE_PUBLIC_KEY_SPEEDUP_TIME_MINUTES
                ):
                    return self._extract_key(jwks, kid)

                # Past speedup window — use a marker to avoid stampeding
                try:
                    won_marker = self._cache.put_marker(
                        PUBLIC_KEY_REFRESH_MARKER,
                        ttl_seconds=settings.AUTH_SERVER_TIMEOUT_SECONDS,
                    )
                except Exception:
                    won_marker = True
                if not won_marker:
                    logger.info("Public key refresh already in progress, using cached key")
                    return self._extract_key(jwks, kid)
                logger.info(
                    "Public key cache stale, refreshing from %s",
                    self.public_key_url,
                )

        try:
            response = self._request_public_key()
        except requests.exceptions.RequestException:
            if jwks is not None:
                logger.warning(
                    "Failed to fetch public key from %s, using cached key",
                    self.public_key_url,
                )
                return self._extract_key(jwks, kid)
            raise TaktileAuthException("No public key found") from None
        else:
            jwks = response.json()
            self._store_public_key(jwks)
            return self._extract_key(jwks, kid)

    def _request_public_key(self) -> requests.Response:
        response = requests.get(
            self.public_key_url,
            timeout=settings.AUTH_SERVER_TIMEOUT_SECONDS,
            cert=self.cert,
        )
        response.raise_for_status()
        return response

    def _store_public_key(self, jwks: t.Any) -> None:
        if self._cache is not None:
            now = int(datetime.datetime.timestamp(datetime.datetime.utcnow()))
            expires = datetime.datetime.utcnow() + datetime.timedelta(
                minutes=settings.CACHE_PUBLIC_KEY_FALLBACK_TIME_MINUTES
            )
            self._cache.put(
                PUBLIC_KEY_CACHE_KEY,
                json.dumps((now, jwks)),
                time_to_live=int(datetime.datetime.timestamp(expires)),
            )

    def refresh_public_key(self, *, max_age: datetime.timedelta, kid: str = "taktile-service") -> bool:
        """Replace the public key set in the shared cache when it is unusable or older than ``max_age``.

        Returns whether it stored a new set. A new set is stored only if the key ``kid`` can be read from it.
        Raises ``TaktileAuthException`` when it cannot store one, and then the stored set stays as it is.
        """
        if self._cache is None:
            raise TaktileAuthException("Public key refresh needs a cache")

        stored_is_fresh = False
        try:
            stored_at, stored = json.loads(self._cache.get(PUBLIC_KEY_CACHE_KEY, skip_local_cache=True) or "null")
            self._extract_key(stored, kid)
            # The writer stores a naive UTC time read as local time, so read it back the same way.
            stored_is_fresh = datetime.datetime.utcnow() - datetime.datetime.fromtimestamp(stored_at) < max_age
        except Exception:
            # No usable stored set. The fetch below replaces it.
            pass
        if stored_is_fresh:
            return False

        try:
            jwks = self._request_public_key().json()
            self._extract_key(jwks, kid)
            self._store_public_key(jwks)
        except Exception as exc:
            raise TaktileAuthException("Public key refresh failed") from exc
        return True

    def renew_cached_token(self, token: str, *, max_age: datetime.timedelta) -> TokenRenewal:
        """Exchange a cached token older than ``max_age`` for a new one with the same identity and scope.

        Reads and writes no token entry: the caller applies the result. RENEWED carries the replacement,
        REFUSED means taktile-api refused the token (401 or 403). Raises on any other failure.

        Every exchange carries the renewal marker, so taktile-api does not count it as use of the API key,
        whatever ``report_api_key_use`` is. A client that serves an API key's token from the cache needs
        ``report_api_key_use`` on to keep that key's "Last used" advancing.
        """
        try:
            current = self.decode_id_token(token=token)
        except InvalidAuthException:
            return TokenRenewal(RenewalOutcome.NOT_RENEWABLE)
        # Services with other scopes share the cache realm; this client's scope would narrow or widen their tokens.
        if current.org_id != self._organization_id or current.workspace_id != self._workspace_id:
            return TokenRenewal(RenewalOutcome.NOT_RENEWABLE)
        if time.time() - current.iat < max_age.total_seconds():
            return TokenRenewal(RenewalOutcome.FRESH)

        response = self._refresh_jwt(session_state=SessionState(api_key=None, jwt=token), renewal=True)
        if not isinstance(response, AuthClient.JWTResponseSuccess):
            exc = response.exception
            if isinstance(exc, requests.exceptions.HTTPError) and exc.response.status_code in (401, 403):
                return TokenRenewal(RenewalOutcome.REFUSED)
            raise TaktileAuthException("Token renewal failed") from exc

        try:
            renewed = self.decode_id_token(token=response.token)
        except InvalidAuthException as exc:
            raise TaktileAuthException("The renewed token does not decode") from exc
        if any(
            getattr(renewed, c) != getattr(current, c) for c in ("sub", "jti", "aud", "org_id", "workspace_id", "act")
        ):
            raise TaktileAuthException("The renewed token has another identity or scope")
        return TokenRenewal(RenewalOutcome.RENEWED, response.token)

    def decode_id_token(
        self,
        *,
        token: t.Optional[str] = None,
        key: t.Optional[str] = None,
        kid: str = "taktile-service",
    ) -> TaktileIdToken:
        if not token:
            raise InvalidAuthException("no-auth-provided")
        # PEP-295: any wire-format prefix is opaque to JWT validation —
        # strip before handing the token to PyJWT so callers can pass the
        # raw header value transparently.
        _, inner_token = parse_session_prefix(token)
        try:
            public_key = self.get_public_key(key=key, kid=kid)
            payload = jwt.decode(
                inner_token,
                public_key,
                algorithms=[ALGORITHM],
                audience=self._audiences,
            )
            return TaktileIdToken(**payload)
        except jwt.ExpiredSignatureError as exc:
            raise InvalidAuthException("signature-expired") from exc
        except (jwt.PyJWTError, ValidationError) as exc:
            raise InvalidAuthException("could-not-validate") from exc

    def get_access(
        self,
        *,
        session_state: SessionState,
        key: t.Optional[str] = None,
        kid: str = "taktile-service",
        weight: int = 1,
    ) -> t.Tuple[TaktileIdToken, SessionState]:
        if not session_state.api_key and not session_state.jwt:
            raise InvalidAuthException("no-auth-proved")

        method = "id_token" if session_state.jwt else "cache"
        t0 = time.perf_counter()
        success = True
        try:
            self._record_recursion_hop(session_state=session_state, weight=weight)

            if session_state.jwt:
                return (
                    self.decode_id_token(token=session_state.jwt, key=key, kid=kid),
                    session_state,
                )

            if cache_response := self._get_from_cache(session_state=session_state, key=key):
                session_state.jwt = cache_response.token
                should_refresh = not cache_response.is_in_speedup_window

                # If local cache is stale, consult backing store (DDB)
                # — another instance may have already refreshed.
                if should_refresh:
                    cache_response = self._get_from_cache(
                        session_state=session_state,
                        key=key,
                        skip_local_cache=True,
                    )
                    if cache_response:
                        session_state.jwt = cache_response.token
                        should_refresh = not cache_response.is_in_speedup_window
                    else:
                        # Another instance may have purged the entry — drop the local copy too.
                        session_state.jwt = None
            else:
                should_refresh = False

            # Avoid multiple concurrent workers refreshing the same token
            # simultaneously (stampede). We use a cache marker as a simple
            # lock: the first worker to set it wins and performs the refresh,
            # while others skip the refresh and keep using the current
            # (still valid) token a little past its speedup window.
            if should_refresh and self._cache and session_state.api_key:
                cache_key = self._get_cache_key(str(session_state.api_key))
                marker_key = f"{REFRESH_MARKER_PREFIX}{cache_key}"
                try:
                    won_marker = self._cache.put_marker(
                        marker_key,
                        ttl_seconds=settings.AUTH_SERVER_TIMEOUT_SECONDS,
                    )
                except Exception:
                    # Fall through if the cache doesn't support put_marker
                    won_marker = True

                if not won_marker:
                    logger.info("JWT refresh already in progress, using cached token")
                    should_refresh = False
                else:
                    logger.info("JWT cache stale, refreshing from taktile-api")

            if not session_state.jwt or should_refresh:
                tapi_response = self._refresh_jwt(session_state=session_state)

                if isinstance(tapi_response, AuthClient.JWTResponseSuccess):
                    method = "refresh"
                    session_state.jwt = tapi_response.token
                    if self._cache:
                        expires = datetime.datetime.utcnow() + self._cache_fallback_time
                        self._cache.put(
                            self._get_cache_key(str(session_state.api_key)),
                            tapi_response.token,
                            time_to_live=int(datetime.datetime.timestamp(expires)),
                        )
                elif isinstance(
                    tapi_response,
                    AuthClient.JWTResponseAllowedFailure,
                ):
                    if not session_state.jwt:
                        raise InvalidAuthException(
                            "Invalid authentication credentials"
                            " provided (no cached token). Check"
                            " again your credentials."
                        ) from tapi_response.exception
                elif isinstance(
                    tapi_response,
                    AuthClient.JWTResponseForbiddenFailure,
                ):
                    # Purge so an outage cannot revive a revoked key. HTTPError only:
                    # other errors also land here and say nothing about the key.
                    if self._cache and isinstance(tapi_response.exception, requests.exceptions.HTTPError):
                        self._cache.delete(self._get_cache_key(str(session_state.api_key)))
                    raise InvalidAuthException(
                        "Invalid authentication credentials provided. Check again your credentials."
                    ) from tapi_response.exception

            id_token = self.decode_id_token(token=session_state.jwt, key=key, kid=kid)
            if (
                self._api_key_use_report_enabled
                and method == "cache"
                and self._cache is not None
                and session_state.api_key
                and session_state.jwt
            ):
                self._maybe_report_api_key_use(
                    cache=self._cache, api_key=str(session_state.api_key), token=session_state.jwt
                )
            return id_token, session_state
        except Exception:
            success = False
            raise
        finally:
            if session_state.session_prefix:
                log_session_hop(session_state.session_prefix, weight, success)
            duration_ms = (time.perf_counter() - t0) * 1000
            emit_metric(
                "GetAccessDuration",
                duration_ms,
                {"Method": method, "Success": str(success)},
            )

    def _get_from_cache(
        self,
        *,
        session_state: SessionState,
        key: t.Optional[str],
        skip_local_cache: bool = False,
    ) -> t.Optional[CacheResponse]:
        """
        Take a look at PEP 76: Auth Cache Router for details on this logic
        """

        if self._cache is None or session_state.api_key is None:
            return None

        cache_key = self._get_cache_key(str(session_state.api_key))
        if self._extend_on_use:
            expires = datetime.datetime.utcnow() + self._cache_fallback_time
            cached_jwt: t.Optional[str] = t.cast(t.Any, self._cache).get_and_extend(
                cache_key, time_to_live=int(datetime.datetime.timestamp(expires)), skip_local_cache=skip_local_cache
            )
        else:
            try:
                cached_jwt = self._cache.get(cache_key, skip_local_cache=skip_local_cache)
            except TypeError:
                logger.warning("Cache does not support skip_local_cache, falling back to local cache")
                cached_jwt = self._cache.get(cache_key)

        if not cached_jwt:
            return None

        try:
            token = self.decode_id_token(token=cached_jwt, key=key)
        except InvalidAuthException:
            self._cache.delete(cache_key)
            return None

        issue_time = datetime.datetime.fromtimestamp(float(token.iat))

        is_in_speedup_window = datetime.datetime.utcnow() < issue_time + self._cache_speedup_time

        return AuthClient.CacheResponse(token=cached_jwt, is_in_speedup_window=is_in_speedup_window)

    def fetch_jwt(
        self,
        *,
        session_state: SessionState,
        expires_seconds: int,
        organization_id: t.Optional[str] = None,
        workspace_id: t.Optional[str] = None,
        roles: t.Optional[t.Sequence[str]] = None,
        resource: t.Optional[str] = None,
        actor: t.Optional[RequestableActor] = None,
    ) -> t.Union[
        JWTResponseSuccess,
        JWTResponseAllowedFailure,
        JWTResponseForbiddenFailure,
    ]:
        """
        Take a look at PEP 76: Auth Cache Router for details on this logic.

        ``organization_id`` / ``workspace_id`` / ``roles`` forward as
        query params to ``/access-token`` so the auth server mints a
        scope-narrowed JWT. ``roles`` is sent as a repeated query param
        (``?roles=a&roles=b``) and subsets the mint to the named roles.
        Omit all of them for an unscoped mint (backwards-compatible
        default).

        ``resource`` is the RFC 8707 resource indicator: the audience the
        minted token is for. An auth server that does not implement it
        ignores the param and mints its default audience.

        ``actor`` names the party the caller acts on behalf of, limited
        to the requestable actors, and forwards as the ``actor`` query
        param.
        """
        return self._fetch_jwt(
            session_state=session_state,
            expires_seconds=expires_seconds,
            organization_id=organization_id,
            workspace_id=workspace_id,
            roles=roles,
            resource=resource,
            actor=actor,
        )

    def _fetch_jwt(
        self,
        *,
        session_state: SessionState,
        expires_seconds: int,
        organization_id: t.Optional[str] = None,
        workspace_id: t.Optional[str] = None,
        roles: t.Optional[t.Sequence[str]] = None,
        resource: t.Optional[str] = None,
        actor: t.Optional[RequestableActor] = None,
        renewal: bool = False,
    ) -> t.Union[
        JWTResponseSuccess,
        JWTResponseAllowedFailure,
        JWTResponseForbiddenFailure,
    ]:
        """Exchange at ``/access-token``.

        ``renewal`` marks a background renewal of a cached token, which
        taktile-api does not count as use of the API key.
        """
        # PEP-295 prefix is for *customer* hop accounting. The internal
        # access-token exchange is not a hop — the prefix would only
        # corrupt the credential the taktile-api auth server validates
        # (e.g. ``X-Api-Key: <uuid7>+<api_key>`` is not a valid api key).
        # Send bare wire format here; the caller's ``session_state``
        # still carries the prefix for downstream emission.
        bare_state = SessionState(
            api_key=session_state.api_key,
            jwt=session_state.jwt,
            session_prefix=None,
        )
        params: t.Dict[str, t.Any] = {"expires_seconds": expires_seconds}
        if organization_id is not None:
            params["organization_id"] = organization_id
        if workspace_id is not None:
            params["workspace_id"] = workspace_id
        if roles is not None:
            params["roles"] = list(roles)
        if resource is not None:
            params["resource"] = resource
        if actor is not None:
            params["actor"] = actor.value
        if renewal:
            params["renewal"] = "true"
        try:
            res = requests.post(
                self.access_token_url,
                headers=bare_state.to_auth_headers(),
                timeout=settings.AUTH_SERVER_TIMEOUT_SECONDS,
                params=params,
                cert=self.cert,
            )
            res.raise_for_status()
            id_token = res.json()["id_token"]
            return AuthClient.JWTResponseSuccess(token=id_token)

        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            return AuthClient.JWTResponseAllowedFailure(exception=exc)
        except requests.exceptions.HTTPError as exc:
            if exc.response.status_code in (404, 429, 499) or exc.response.status_code >= 500:
                return AuthClient.JWTResponseAllowedFailure(exception=exc)
            return AuthClient.JWTResponseForbiddenFailure(exception=exc)
        except Exception as exc:
            return AuthClient.JWTResponseForbiddenFailure(exception=exc)

    def _refresh_jwt(
        self, *, session_state: SessionState, renewal: bool = False
    ) -> t.Union[
        JWTResponseSuccess,
        JWTResponseAllowedFailure,
        JWTResponseForbiddenFailure,
    ]:
        if renewal:
            return self._fetch_jwt(
                session_state=session_state,
                expires_seconds=int(self._cache_fallback_time.total_seconds()),
                organization_id=self._organization_id,
                workspace_id=self._workspace_id,
                resource=self._resource,
                renewal=True,
            )
        return self.fetch_jwt(
            session_state=session_state,
            expires_seconds=int(self._cache_fallback_time.total_seconds()),
            organization_id=self._organization_id,
            workspace_id=self._workspace_id,
            resource=self._resource,
        )

    def _maybe_report_api_key_use(self, *, cache: Cache, api_key: str, token: str) -> None:
        """Start a use report for ``api_key`` unless one was started for it within the interval.

        Waits for the report at most ``API_KEY_USE_REPORT_BUDGET_SECONDS`` and never raises.
        """
        try:
            cache_key = blake2b(api_key.encode()).hexdigest()
            now = time.monotonic()
            with self._api_key_use_lock:
                if cache_key in self._api_key_use_pending:
                    # Checked before the reservation and the queue size, because a queued key already has its slot.
                    self._api_key_use_pending[cache_key] = (token, now)
                    return
                reserved_at = self._api_key_use_reserved_at.get(cache_key, -math.inf)
                # A reservation lasts as long as the marker this client may have set, so a lone client
                # does not claim against its own live marker.
                if now - reserved_at < API_KEY_USE_REPORT_INTERVAL_SECONDS + API_KEY_USE_MARKER_CLAIM_ALLOWANCE_SECONDS:
                    return
                queue_full = len(self._api_key_use_pending) >= API_KEY_USE_REPORT_MAX_PENDING
                self._api_key_use_reserved_at[cache_key] = now
                if now - self._api_key_use_pruned_at >= API_KEY_USE_REPORT_INTERVAL_SECONDS:
                    self._api_key_use_pruned_at = now
                    self._api_key_use_reserved_at = {
                        reserved_key: at
                        for reserved_key, at in self._api_key_use_reserved_at.items()
                        if now - at < API_KEY_USE_REPORT_INTERVAL_SECONDS + API_KEY_USE_MARKER_CLAIM_ALLOWANCE_SECONDS
                    }
                if not queue_full:
                    self._api_key_use_pending[cache_key] = (token, now)
                    if self._api_key_use_worker_running:
                        return
                    self._api_key_use_worker_running = True
                    thread = threading.Thread(
                        target=self._drain_api_key_use_reports,
                        kwargs={"cache": cache},
                        name="taktile-auth-api-key-use-report",
                        daemon=True,
                    )
                    self._api_key_use_thread = thread
            if queue_full:
                logger.warning("API key use report not sent: %s", "overflow")
                emit_metric("ApiKeyUseReport", 1, {"Outcome": "overflow"}, unit="Count")
                return
            try:
                thread.start()
            except Exception:
                # Only a started worker empties the queue, so drop what it would have sent.
                with self._api_key_use_lock:
                    self._api_key_use_pending.clear()
                    self._api_key_use_worker_running = False
                raise
            thread.join(timeout=settings.API_KEY_USE_REPORT_BUDGET_SECONDS)
        except Exception as exc:
            logger.warning("API key use report not started: %s", type(exc).__name__)

    def _drain_api_key_use_reports(self, *, cache: Cache) -> None:
        """Send the pending use reports one at a time, oldest first, until none is left. Never raises."""
        while True:
            with self._api_key_use_lock:
                if not self._api_key_use_pending:
                    self._api_key_use_worker_running = False
                    return
                cache_key = next(iter(self._api_key_use_pending))
                token, hit_at = self._api_key_use_pending.pop(cache_key)
                now = time.monotonic()
                # A hit older than the interval is no current use. Nothing is sent for it, so its key
                # is no longer reserved and the next hit for the key is reported. A reservation newer
                # than the hit belongs to a report sent after the hit was queued, and stays.
                stale = now - hit_at >= API_KEY_USE_REPORT_INTERVAL_SECONDS
                if stale:
                    if self._api_key_use_reserved_at.get(cache_key, math.inf) <= hit_at:
                        del self._api_key_use_reserved_at[cache_key]
                else:
                    self._api_key_use_reserved_at[cache_key] = now
            if self._send_api_key_use_report(cache=cache, cache_key=cache_key, token=token, stale=stale):
                # The next interval starts after the POST, so a slow send does not shorten it.
                with self._api_key_use_lock:
                    self._api_key_use_reserved_at[cache_key] = time.monotonic()

    def _send_api_key_use_report(self, *, cache: Cache, cache_key: str, token: str, stale: bool) -> bool:
        """Send one use report if the hit is not ``stale`` and this client wins the shared marker. Never raises.

        Returns whether the POST was sent, whatever its answer.
        """
        # Nothing here decodes a token, so these catches cannot hide an InvalidAuthException.
        outcome = "marker_failed"
        try:
            claimed_at = time.monotonic()
            if stale:
                outcome = "stale"
            elif not cache.put_marker(
                f"{API_KEY_USE_MARKER_PREFIX}{cache_key}",
                ttl_seconds=API_KEY_USE_REPORT_INTERVAL_SECONDS + API_KEY_USE_MARKER_CLAIM_ALLOWANCE_SECONDS,
            ):
                outcome = "deduplicated"
            elif time.monotonic() - claimed_at >= API_KEY_USE_MARKER_CLAIM_ALLOWANCE_SECONDS:
                outcome = "marker_late"
            else:
                outcome = "failed"
                res = self._api_key_use_session.post(
                    self._api_key_use_url,
                    headers=SessionState(api_key=None, jwt=token).to_auth_headers(),
                    timeout=settings.API_KEY_USE_REPORT_TIMEOUT_SECONDS,
                    cert=self.cert,
                )
                outcome = "sent" if res.ok else "refused"
        except Exception:
            pass
        try:
            emit_metric("ApiKeyUseReport", 1, {"Outcome": outcome}, unit="Count")
            if outcome not in ("sent", "deduplicated"):
                logger.warning("API key use report not sent: %s", outcome)
        except Exception:
            pass
        return outcome in ("sent", "refused", "failed")

    def _get_cache_key(self, key: str) -> str:
        salt = self._salt if self._salt else ""
        return blake2b(f"{salt}{key}".encode()).hexdigest()

    def _record_recursion_hop(self, *, session_state: SessionState, weight: int) -> None:
        """PEP-295 hop accounting.

        - **First hop** (no inbound prefix): the auth check originates
          at the edge of our system. Mint a fresh session prefix so
          downstream services can chain, but **skip the DDB write** —
          single-hop requests should pay zero recursion latency.

        - **Subsequent hop** (prefix already present): an upstream
          service stamped this request. Record the weight against the
          existing prefix; ``record_hop`` raises ``LoopDetectedException``
          under ``error`` mode if the abort threshold is crossed.

        No-op when no gate is configured or the caller opts out via
        ``weight=0``.
        """
        if self._recursion_gate is None or weight <= 0:
            return
        if not session_state.session_prefix:
            session_state.session_prefix = self._recursion_gate.start_session()
            return
        self._recursion_gate.record_hop(
            session_prefix=session_state.session_prefix,
            weight=weight,
        )

    def is_recursion_aborted(self, session_prefix: t.Optional[str]) -> bool:
        """Whether ``session_prefix`` has crossed the PEP-295 abort threshold.

        Lets a downstream consumer turn a failure into a terminal recursion
        stop. ``False`` when recursion checking is disabled or no prefix is
        given.
        """
        if self._recursion_gate is None or not session_prefix:
            return False
        return self._recursion_gate.is_aborted(session_prefix)
