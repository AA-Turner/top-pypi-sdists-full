"""SegmentStream's workload tokens: how a deployed engine service recognizes the platform's
forwarding.

The platform authorizes a member's run start or read, then forwards it to the workspace's pipeline
service with a short-lived ES256 token it signs with the key that signs app tokens: the type
``segmentstream-ontology-workload+jwt``, the issuer the platform's origin, the audience
``pipeline:<application id>`` and the subject ``platform:<workspace id>``. The service checks the
signature against the platform's published key set, ``/api/v1/app-sessions/jwks`` on the platform
origin.

Everything the check needs is already in the deployment's environment: ``SEGMENTSTREAM_URL``,
``SEGMENTSTREAM_APPLICATION_ID``, ``SEGMENTSTREAM_WORKSPACE_ID`` and
``SEGMENTSTREAM_ORGANIZATION_ID``, the identifiers every workspace service receives.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from segmentstream._deployment_credentials import (
    ORGANIZATION_ID_ENV,
    SEGMENTSTREAM_URL_ENV,
    WORKSPACE_ID_ENV,
)

APPLICATION_ID_ENV = "SEGMENTSTREAM_APPLICATION_ID"
TOKEN_TYPE = "segmentstream-ontology-workload+jwt"
JWKS_PATH = "/api/v1/app-sessions/jwks"
#: How far a token's times may disagree with this machine's clock.
CLOCK_SKEW_SECONDS = 5
#: The platform issues these tokens for two minutes; a longer one was not issued for a single call.
MAXIMUM_LIFETIME_SECONDS = 300
#: The key set is read again after this long, and at most this often for an unknown key id.
KEY_SET_TTL_SECONDS = 300.0
KEY_SET_REFRESH_SECONDS = 30.0
_KEY_SET_TIMEOUT_SECONDS = 5
_MAXIMUM_KEY_SET_BYTES = 65_536
_MAXIMUM_TOKEN_BYTES = 16_384
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
_ORGANIZATION_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class TokenRefused(Exception):
    """The token is not one the platform issued for this service: it is answered 401."""


class KeySetUnavailable(Exception):
    """The platform's key set could not be read: the caller may retry, it is answered 503."""


@dataclass(frozen=True)
class PlatformIdentity:
    """Whom a forwarded call must come from, as the deployment's environment names it."""

    issuer: str
    application_id: str
    workspace_id: str
    organization_id: str

    @property
    def audience(self) -> str:
        return f"pipeline:{self.application_id}"

    @property
    def subject(self) -> str:
        return f"platform:{self.workspace_id}"

    @property
    def key_set_url(self) -> str:
        return f"{self.issuer}{JWKS_PATH}"

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None) -> PlatformIdentity | None:
        """The identity, or None when the environment does not hold a valid one."""
        environment = os.environ if environ is None else environ
        url = environment.get(SEGMENTSTREAM_URL_ENV, "").rstrip("/")
        application_id = environment.get(APPLICATION_ID_ENV, "")
        workspace_id = environment.get(WORKSPACE_ID_ENV, "")
        organization_id = environment.get(ORGANIZATION_ID_ENV, "")
        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("https", "http")
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or (parsed.scheme == "http" and parsed.hostname not in ("localhost", "127.0.0.1"))
            or _UUID.fullmatch(application_id) is None
            or _UUID.fullmatch(workspace_id) is None
            or _ORGANIZATION_ID.fullmatch(organization_id) is None
        ):
            return None
        return cls(
            f"{parsed.scheme}://{parsed.netloc}",
            application_id.lower(),
            workspace_id.lower(),
            organization_id,
        )


def _fetch_key_set(url: str) -> bytes:
    """Reads the key set without following redirects; its body, bounded by one extra byte."""
    from segmentstream._managed_credentials import _NoRedirectHandler

    request = Request(url, headers={"Accept": "application/json"})
    with build_opener(_NoRedirectHandler()).open(
        request, timeout=_KEY_SET_TIMEOUT_SECONDS
    ) as response:
        body: bytes = response.read(_MAXIMUM_KEY_SET_BYTES + 1)
        return body


class KeySet:
    """The platform's public signing keys, cached; an unknown key id rereads them, rate-limited."""

    def __init__(
        self,
        url: str,
        fetch: Callable[[str], bytes] = _fetch_key_set,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._url = url
        self._fetch = fetch
        self._clock = clock
        self._lock = threading.Lock()
        self._keys: dict[str, Any] = {}
        self._fetched_at: float | None = None

    def key(self, kid: str) -> Any:
        with self._lock:
            now = self._clock()
            stale = self._fetched_at is None or now - self._fetched_at >= KEY_SET_TTL_SECONDS
            unknown = kid not in self._keys and (
                self._fetched_at is None or now - self._fetched_at >= KEY_SET_REFRESH_SECONDS
            )
            if stale or unknown:
                self._keys = self._read()
                self._fetched_at = now
            key = self._keys.get(kid)
        if key is None:
            raise TokenRefused("unknown signing key")
        return key

    def _read(self) -> dict[str, Any]:
        from jwt import PyJWK
        from jwt.exceptions import PyJWKError

        try:
            raw = self._fetch(self._url)
        except Exception as error:  # noqa: BLE001 - every transport failure is the same to callers
            raise KeySetUnavailable(f"{type(error).__name__}: {error}") from error
        if len(raw) > _MAXIMUM_KEY_SET_BYTES:
            raise KeySetUnavailable("the key set is larger than allowed")
        try:
            document = json.loads(raw)
        except (UnicodeDecodeError, ValueError) as error:
            raise KeySetUnavailable("the key set is not JSON") from error
        entries = document.get("keys") if isinstance(document, dict) else None
        if not isinstance(entries, list):
            raise KeySetUnavailable("the key set has no keys")
        keys: dict[str, Any] = {}
        for entry in entries:
            if (
                not isinstance(entry, dict)
                or entry.get("kty") != "EC"
                or entry.get("crv") != "P-256"
                or not isinstance(entry.get("kid"), str)
                or "d" in entry
            ):
                continue
            try:
                keys[entry["kid"]] = PyJWK.from_dict(entry, algorithm="ES256").key
            except PyJWKError:
                continue
        return keys


class PlatformTokenVerifier:
    """Verifies the workload tokens the platform sends with the requests it forwards."""

    def __init__(
        self,
        identity: PlatformIdentity,
        keys: KeySet | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.identity = identity
        self._keys = keys if keys is not None else KeySet(identity.key_set_url)
        self._clock = clock

    def verify(self, token: str) -> dict[str, Any]:
        """The token's claims; raises :class:`TokenRefused` or :class:`KeySetUnavailable`."""
        import jwt

        if not token or len(token) > _MAXIMUM_TOKEN_BYTES:
            raise TokenRefused("no token")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as error:
            raise TokenRefused("malformed token") from error
        kid = header.get("kid")
        if (
            header.get("alg") != "ES256"
            or header.get("typ") != TOKEN_TYPE
            or not isinstance(kid, str)
        ):
            raise TokenRefused("not a workload token")
        key = self._keys.key(kid)
        try:
            claims: dict[str, Any] = jwt.decode(
                token,
                key,
                algorithms=["ES256"],
                audience=self.identity.audience,
                issuer=self.identity.issuer,
                leeway=CLOCK_SKEW_SECONDS,
                options={"require": ["exp", "iat", "iss", "aud", "sub", "jti"]},
            )
        except jwt.PyJWTError as error:
            raise TokenRefused(f"{type(error).__name__}: {error}") from error
        now = self._clock()
        issued_at, expires_at = claims.get("iat"), claims.get("exp")
        if (
            claims.get("sub") != self.identity.subject
            or claims.get("wsp") != self.identity.workspace_id
            or claims.get("org") != self.identity.organization_id
            or not isinstance(claims.get("jti"), str)
            or not claims["jti"].strip()
            or type(issued_at) is not int
            or type(expires_at) is not int
            or issued_at > now + CLOCK_SKEW_SECONDS
            or expires_at <= issued_at
            or expires_at - issued_at > MAXIMUM_LIFETIME_SECONDS
        ):
            raise TokenRefused("claims do not name this service")
        return claims


_lock = threading.Lock()
_verifier: PlatformTokenVerifier | None = None
_configured = False


def configure(verifier: PlatformTokenVerifier | None) -> None:
    """Installs a verifier (tests); ``None`` forgets it, so the environment's is built again."""
    global _verifier, _configured
    with _lock:
        _verifier = verifier
        _configured = verifier is not None


def current() -> PlatformTokenVerifier | None:
    """The verifier for the deployment's environment, or None when it names no platform identity."""
    global _verifier
    with _lock:
        if _configured:
            return _verifier
        identity = PlatformIdentity.from_environment()
        if identity is None:
            return None
        if _verifier is None or _verifier.identity != identity:
            _verifier = PlatformTokenVerifier(identity)
        return _verifier
