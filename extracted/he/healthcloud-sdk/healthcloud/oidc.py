"""OpenID Connect sign-in for HealthCloud (standard OIDC).

HealthCloud APIs accept access tokens from your OIDC identity provider only. This module
gets them with standard flows against the issuer's discovery document:

- Authorization code with S256 PKCE. Build the sign-in URL with
  :meth:`OidcSignIn.authorization_request`, send the user there, then call
  :meth:`OidcSignIn.exchange_code` with the callback URL. Native and command-line
  apps can let :meth:`OidcSignIn.sign_in_with_browser` run the whole flow on a
  loopback redirect (RFC 8252).
- Device authorization grant (RFC 8628) for headless use, where the client
  allows it: :meth:`OidcSignIn.start_device_authorization`, then
  :meth:`OidcSignIn.poll_device_token`.
- Refresh (:meth:`OidcSignIn.refresh`), sign-out (:meth:`OidcSignIn.sign_out`,
  :meth:`OidcSignIn.end_session_url`) and revocation.
- Client credentials (:meth:`OidcSignIn.client_credentials`) for confidential
  service clients.

There is no password grant (RFC 9700 says it must not be used). Pass the access
token to an SDK with ``set_access_token``.

The APIs need a token for exactly one organization (the tenant). Ask for it with
``organization="<tenant>"``; ``organization="*"`` asks for every membership so an
app can let the user pick one after signing in.

This file is shared verbatim by ``healthcloud-sdk`` and ``healthcloud-tenantadmin``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
import webbrowser
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import TCPServer
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

OIDC_ISSUERS: dict[str, str] = {"dev": "https://dev-auth.health.cloud/realms/healthcloud-dev"}
"""OIDC issuers by environment. Only DEV has one today."""

CLI_CLIENT_ID = "healthcloud-cli"
"""Public client of the ``hc`` CLI (administrators). Loopback PKCE and device grant."""

PATIENT_NATIVE_CLIENT_ID = "patient-native"
"""Public client for native and command-line Patient sign-in. Loopback PKCE."""

DEFAULT_SCOPE = "openid profile email"
LOOPBACK_CALLBACK_PATH = "/oauth/callback"
DEVICE_CODE_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
_MAX_RESPONSE = 256 * 1024
_ERROR_CODE = re.compile(r"[a-z_]{1,64}")
_ORGANIZATION = re.compile(r"\*|[a-z0-9][a-z0-9-]{0,62}")


def _same_secret(value: object, expected: str) -> bool:
    """Constant-time compare that treats non-string or non-ASCII input as a mismatch, never an error."""
    return isinstance(value, str) and value.isascii() and hmac.compare_digest(value, expected)


class OidcError(Exception):
    """An OIDC sign-in step failed. Messages never contain tokens or codes.

    ``error`` is the OAuth error code (for example ``invalid_grant``) when
    the identity provider returned one.
    """

    def __init__(self, message: str, *, error: str | None = None):
        super().__init__(message)
        self.error = error


def oidc_issuer(environment: str) -> str:
    """The OIDC issuer for ``environment``. Only ``dev`` exists; pass an issuer for others."""
    try:
        return OIDC_ISSUERS[environment]
    except KeyError:
        raise OidcError(
            f"No OIDC issuer is known for environment {environment!r}; pass the issuer explicitly."
        ) from None


def scope_with_organization(scope: str = DEFAULT_SCOPE, organization: str | None = None) -> str:
    """``scope`` plus ``organization:<alias>`` (``*`` for every membership) when given."""
    if organization is None:
        return scope
    if not isinstance(organization, str) or not _ORGANIZATION.fullmatch(organization):
        raise OidcError("Organization must be a tenant alias or '*'.")
    return f"{scope} organization:{organization}"


def token_claims(token: str) -> dict[str, Any]:
    """The payload of a JWT, decoded WITHOUT signature verification.

    Use it only to read your own token (expiry, organizations). APIs verify tokens.
    """
    try:
        payload = token.split(".")[1]
        value = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except Exception:
        raise OidcError("The token is not a readable JWT.") from None
    if not isinstance(value, dict):
        raise OidcError("The token is not a readable JWT.")
    return value


def token_organizations(token: str) -> list[str]:
    """Organization aliases in an access token's ``organization`` claim (list or object form)."""
    claim = token_claims(token).get("organization")
    if isinstance(claim, list):
        return [item for item in claim if isinstance(item, str)]
    if isinstance(claim, dict):
        return [item for item in claim if isinstance(item, str)]
    if isinstance(claim, str):
        return [claim]
    return []


@dataclass(frozen=True)
class TokenSet:
    """Tokens from the identity provider's token endpoint. ``repr`` never shows token values."""

    access_token: str = field(repr=False)
    expires_in: int
    token_type: str = "Bearer"
    refresh_token: str | None = field(default=None, repr=False)
    refresh_expires_in: int | None = None
    id_token: str | None = field(default=None, repr=False)
    scope: str | None = None

    @property
    def claims(self) -> dict[str, Any]:
        """Unverified access-token claims (see :func:`token_claims`)."""
        return token_claims(self.access_token)

    @property
    def organizations(self) -> list[str]:
        return token_organizations(self.access_token)


@dataclass(frozen=True)
class AuthorizationRequest:
    """One PKCE sign-in attempt. Keep it until the callback; use it once."""

    url: str
    redirect_uri: str
    scope: str
    state: str = field(repr=False)
    nonce: str = field(repr=False)
    code_verifier: str = field(repr=False)


@dataclass(frozen=True)
class DeviceAuthorization:
    """Show ``verification_uri_complete`` (or ``verification_uri`` and ``user_code``) to the user."""

    user_code: str
    verification_uri: str
    verification_uri_complete: str | None
    expires_in: int
    interval: int
    device_code: str = field(repr=False)
    code_verifier: str = field(repr=False)


def _pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return verifier, challenge


def _strict_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


# Longest token or device-code lifetime accepted (one year); larger values are treated as malformed.
_MAX_LIFETIME_SECONDS = 365 * 24 * 3600


def _https_or_loopback(url: object) -> bool:
    if not isinstance(url, str):
        return False
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        parsed.port  # noqa: B018 - raises ValueError for a malformed port
    except ValueError:
        return False
    return bool(hostname) and (
        parsed.scheme == "https" or (parsed.scheme == "http" and hostname in {"127.0.0.1", "localhost", "::1"})
    )


class OidcSignIn:
    """Standard OIDC against one issuer for one client.

    ``issuer`` is the OIDC issuer URL (see :func:`oidc_issuer`). Public clients
    (``healthcloud-cli``, ``patient-native`` and the web apps' clients) have no
    secret. ``http_client`` is optional; the helper owns and closes its own.
    """

    def __init__(
        self,
        issuer: str,
        client_id: str,
        *,
        http_client: httpx.Client | None = None,
        timeout: float = 30.0,
    ):
        if not _https_or_loopback(issuer) or urlsplit(issuer).query or urlsplit(issuer).fragment:
            raise OidcError("The OIDC issuer must be an https URL.")
        if not isinstance(client_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", client_id):
            raise OidcError("The client id is invalid.")
        self.issuer = issuer.rstrip("/")
        self.client_id = client_id
        self.timeout = timeout
        self._client = http_client
        self._owns_client = http_client is None
        self._metadata: dict[str, Any] | None = None

    @classmethod
    def for_environment(cls, environment: str, client_id: str, **kwargs: Any) -> OidcSignIn:
        return cls(oidc_issuer(environment), client_id, **kwargs)

    # ── plumbing ─────────────────────────────────────────────────────────

    @property
    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(follow_redirects=False, timeout=self.timeout)
        return self._client

    def close(self) -> None:
        if self._owns_client and self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> OidcSignIn:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def _request(self, method: str, url: str, *, data: Mapping[str, str] | None = None) -> httpx.Response:
        try:
            return self._http.request(
                method,
                url,
                data=dict(data) if data is not None else None,
                headers={"Accept": "application/json"},
                timeout=self.timeout,
            )
        except httpx.HTTPError:
            raise OidcError("Could not reach the identity provider.") from None

    @staticmethod
    def _json(response: httpx.Response) -> dict[str, Any]:
        if len(response.content) > _MAX_RESPONSE:
            raise OidcError("The identity provider returned an oversized response.")
        try:
            value = json.loads(response.content or b"{}", object_pairs_hook=_strict_pairs)
        except ValueError:
            raise OidcError(
                f"The identity provider returned an unreadable response (HTTP {response.status_code})."
            ) from None
        if not isinstance(value, dict):
            raise OidcError(f"The identity provider returned an unexpected response (HTTP {response.status_code}).")
        return value

    @classmethod
    def _oauth_error(cls, response: httpx.Response) -> OidcError:
        try:
            error = cls._json(response).get("error")
        except OidcError:
            error = None
        code = error if isinstance(error, str) and _ERROR_CODE.fullmatch(error) else None
        detail = f" ({code})" if code else ""
        return OidcError(
            f"The identity provider refused the request (HTTP {response.status_code}){detail}.", error=code
        )

    def metadata(self) -> dict[str, Any]:
        """The issuer's discovery document, checked against the configured issuer."""
        if self._metadata is None:
            response = self._request("GET", self.issuer + "/.well-known/openid-configuration")
            if response.status_code != 200:
                raise OidcError(f"OIDC discovery failed (HTTP {response.status_code}).")
            value = self._json(response)
            if value.get("issuer") != self.issuer or not all(
                _https_or_loopback(value.get(key)) for key in ("authorization_endpoint", "token_endpoint")
            ):
                raise OidcError("OIDC discovery does not match the configured issuer.")
            self._metadata = value
        return self._metadata

    def _endpoint(self, name: str) -> str:
        url = self.metadata().get(name)
        if not _https_or_loopback(url):
            raise OidcError(f"This issuer does not offer {name.replace('_', ' ')}.")
        return url

    def _token(self, data: Mapping[str, str]) -> TokenSet:
        response = self._request("POST", self._endpoint("token_endpoint"), data=data)
        if response.status_code != 200:
            raise self._oauth_error(response)
        return self._token_set(self._json(response))

    @staticmethod
    def _token_set(value: Mapping[str, Any]) -> TokenSet:
        access = value.get("access_token")
        token_type = value.get("token_type")
        expires = value.get("expires_in")
        if (
            not isinstance(access, str)
            or not access
            or not isinstance(token_type, str)
            or token_type.casefold() != "bearer"
            or type(expires) is not int
            or not 0 < expires <= _MAX_LIFETIME_SECONDS
        ):
            raise OidcError("The identity provider returned an invalid token response.")

        def optional_str(key: str) -> str | None:
            item = value.get(key)
            return item if isinstance(item, str) and item else None

        refresh_expires = value.get("refresh_expires_in")
        return TokenSet(
            access_token=access,
            expires_in=expires,
            token_type="Bearer",
            refresh_token=optional_str("refresh_token"),
            refresh_expires_in=refresh_expires if type(refresh_expires) is int else None,
            id_token=optional_str("id_token"),
            scope=optional_str("scope"),
        )

    # ── authorization code + PKCE ───────────────────────────────────────

    def authorization_request(
        self,
        redirect_uri: str,
        *,
        scope: str = DEFAULT_SCOPE,
        organization: str | None = None,
        prompt: str | None = None,
        extra_params: Mapping[str, str] | None = None,
    ) -> AuthorizationRequest:
        """Build a sign-in URL (authorization code, S256 PKCE, state and nonce)."""
        if not isinstance(redirect_uri, str) or not redirect_uri:
            raise OidcError("A redirect URI is required.")
        full_scope = scope_with_organization(scope, organization)
        verifier, challenge = _pkce()
        state, nonce = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        params = {
            **(dict(extra_params) if extra_params else {}),
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "response_mode": "query",
            "scope": full_scope,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
            "nonce": nonce,
        }
        if prompt is not None:
            params["prompt"] = prompt
        url = self._endpoint("authorization_endpoint") + "?" + urlencode(params)
        return AuthorizationRequest(url, redirect_uri, full_scope, state, nonce, verifier)

    def exchange_code(
        self,
        request: AuthorizationRequest,
        callback_url: str | None = None,
        *,
        code: str | None = None,
        state: str | None = None,
        iss: str | None = None,
    ) -> TokenSet:
        """Exchange the callback's code for tokens after checking ``state`` (and ``iss``)."""
        if callback_url is not None:
            values = parse_qs(urlsplit(callback_url).query, keep_blank_values=True)
            if any(len(items) != 1 for items in values.values()):
                raise OidcError("The sign-in callback is malformed.")
            flat = {key: items[0] for key, items in values.items()}
            error = flat.get("error")
            if error is not None:
                code_value = error if _ERROR_CODE.fullmatch(error) else None
                raise OidcError(
                    f"The identity provider refused the sign-in{f' ({code_value})' if code_value else ''}.",
                    error=code_value,
                )
            code, state, iss = flat.get("code"), flat.get("state"), flat.get("iss")
        if not _same_secret(state, request.state):
            raise OidcError("The sign-in callback does not match this sign-in (state).")
        if iss is not None and iss != self.issuer:
            raise OidcError("The sign-in callback came from another issuer.")
        if not isinstance(code, str) or not code:
            raise OidcError("The sign-in callback has no authorization code.")
        tokens = self._token(
            {
                "grant_type": "authorization_code",
                "client_id": self.client_id,
                "redirect_uri": request.redirect_uri,
                "code": code,
                "code_verifier": request.code_verifier,
            }
        )
        if tokens.id_token is not None:
            nonce = token_claims(tokens.id_token).get("nonce")
            if not _same_secret(nonce, request.nonce):
                raise OidcError("The ID token does not match this sign-in (nonce).")
        return tokens

    def sign_in_with_browser(
        self,
        *,
        scope: str = DEFAULT_SCOPE,
        organization: str | None = None,
        prompt: str | None = None,
        open_browser: Callable[[str], Any] = webbrowser.open,
        on_url: Callable[[str], None] | None = None,
        timeout: float = 300.0,
    ) -> TokenSet:
        """Run authorization code + PKCE through the system browser on a loopback redirect.

        Listens on ``http://127.0.0.1:<random port>/oauth/callback`` (RFC 8252). The
        client must register ``http://127.0.0.1/oauth/callback``. ``on_url`` receives
        the sign-in URL too, so a terminal can print it when no browser opens.
        """
        with _LoopbackCallback(self.issuer) as callback:
            request = self.authorization_request(
                callback.redirect_uri, scope=scope, organization=organization, prompt=prompt
            )
            callback.expect(request.state)
            if on_url is not None:
                on_url(request.url)
            try:
                open_browser(request.url)
            except Exception:
                pass  # The URL was also handed to on_url; the user can open it.
            if not callback.done.wait(timeout):
                raise OidcError("Sign-in timed out before the browser returned.")
            result = callback.result
        if result is None:
            raise OidcError("The sign-in callback was not accepted.")
        if "error" in result:
            error = result["error"]
            code_value = error if _ERROR_CODE.fullmatch(error) else None
            raise OidcError(
                f"The identity provider refused the sign-in{f' ({code_value})' if code_value else ''}.",
                error=code_value,
            )
        return self.exchange_code(request, code=result.get("code"), state=result.get("state"), iss=result.get("iss"))

    # ── device authorization grant (RFC 8628) ───────────────────────────

    def start_device_authorization(
        self, *, scope: str = DEFAULT_SCOPE, organization: str | None = None
    ) -> DeviceAuthorization:
        verifier, challenge = _pkce()
        response = self._request(
            "POST",
            self._endpoint("device_authorization_endpoint"),
            data={
                "client_id": self.client_id,
                "scope": scope_with_organization(scope, organization),
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            },
        )
        if response.status_code != 200:
            raise self._oauth_error(response)
        value = self._json(response)
        device_code, user_code = value.get("device_code"), value.get("user_code")
        uri, complete = value.get("verification_uri"), value.get("verification_uri_complete")
        expires, interval = value.get("expires_in"), value.get("interval", 5)
        if (
            not isinstance(device_code, str)
            or not isinstance(user_code, str)
            or not _https_or_loopback(uri)
            or (complete is not None and not _https_or_loopback(complete))
            or type(expires) is not int
            or not 0 < expires <= _MAX_LIFETIME_SECONDS
            or type(interval) is not int
            or not 0 <= interval <= 3600
        ):
            raise OidcError("The identity provider returned an invalid device authorization.")
        return DeviceAuthorization(user_code, uri, complete, expires, max(interval, 1), device_code, verifier)

    def poll_device_token(
        self,
        device: DeviceAuthorization,
        *,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> TokenSet:
        """Poll until the user approves, denies or the code expires."""
        deadline = clock() + device.expires_in
        interval = device.interval
        while True:
            if cancelled():
                raise OidcError("Device sign-in was cancelled.")
            if clock() >= deadline:
                raise OidcError("The device code expired before sign-in finished.", error="expired_token")
            sleep(interval)
            if cancelled():
                raise OidcError("Device sign-in was cancelled.")
            if clock() >= deadline:
                raise OidcError("The device code expired before sign-in finished.", error="expired_token")
            response = self._request(
                "POST",
                self._endpoint("token_endpoint"),
                data={
                    "grant_type": DEVICE_CODE_GRANT,
                    "client_id": self.client_id,
                    "device_code": device.device_code,
                    "code_verifier": device.code_verifier,
                },
            )
            if response.status_code == 200:
                return self._token_set(self._json(response))
            error = self._oauth_error(response)
            if error.error == "authorization_pending":
                continue
            if error.error == "slow_down":
                interval += 5
                continue
            raise error

    # ── refresh, sign-out, machine use ──────────────────────────────────

    def refresh(self, refresh_token: str, *, scope: str | None = None) -> TokenSet:
        """New tokens from a refresh token. The identity provider may rotate the refresh token: keep the new one."""
        if not isinstance(refresh_token, str) or not refresh_token:
            raise OidcError("A refresh token is required.")
        data = {"grant_type": "refresh_token", "client_id": self.client_id, "refresh_token": refresh_token}
        if scope is not None:
            data["scope"] = scope
        return self._token(data)

    def client_credentials(self, client_secret: str, *, scope: str | None = None) -> TokenSet:
        """A service token for a confidential client with a service account."""
        if not isinstance(client_secret, str) or not client_secret:
            raise OidcError("A client secret is required.")
        data = {"grant_type": "client_credentials", "client_id": self.client_id, "client_secret": client_secret}
        if scope is not None:
            data["scope"] = scope
        return self._token(data)

    def end_session_url(
        self,
        *,
        id_token_hint: str | None = None,
        post_logout_redirect_uri: str | None = None,
        state: str | None = None,
    ) -> str:
        """RP-initiated logout URL for a browser (the redirect must be registered on the client)."""
        params = {"client_id": self.client_id}
        if id_token_hint:
            params["id_token_hint"] = id_token_hint
        if post_logout_redirect_uri:
            params["post_logout_redirect_uri"] = post_logout_redirect_uri
        if state:
            params["state"] = state
        return self._endpoint("end_session_endpoint") + "?" + urlencode(params)

    def sign_out(self, refresh_token: str) -> None:
        """End the identity-provider session behind ``refresh_token`` without a browser."""
        if not isinstance(refresh_token, str) or not refresh_token:
            raise OidcError("A refresh token is required.")
        response = self._request(
            "POST",
            self._endpoint("end_session_endpoint"),
            data={"client_id": self.client_id, "refresh_token": refresh_token},
        )
        if response.status_code not in (200, 204):
            raise self._oauth_error(response)

    def revoke(self, token: str, *, token_type_hint: str = "refresh_token") -> None:
        """Revoke a refresh or access token (RFC 7009)."""
        response = self._request(
            "POST",
            self._endpoint("revocation_endpoint"),
            data={"client_id": self.client_id, "token": token, "token_type_hint": token_type_hint},
        )
        if response.status_code != 200:
            raise self._oauth_error(response)


class _LoopbackCallback:
    """One literal-loopback listener for one sign-in. Never logs request targets."""

    def __init__(self, issuer: str):
        self.issuer = issuer
        self.state: str | None = None
        self.result: dict[str, str] | None = None
        self.done = threading.Event()
        self._stop = threading.Event()

    def expect(self, state: str) -> None:
        self.state = state

    def __enter__(self) -> _LoopbackCallback:
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                self.request.settimeout(2)
                super().setup()

            def log_message(self, *_args):
                pass

            def do_GET(self):
                accepted = False
                try:
                    parsed = urlsplit(self.path)
                    values = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=8)
                    flat = {key: items[0] for key, items in values.items() if len(items) == 1}
                    if (
                        len(self.path) <= 8192
                        and parsed.path == LOOPBACK_CALLBACK_PATH
                        and len(flat) == len(values)
                        and owner.state is not None
                        and _same_secret(flat.get("state"), owner.state)
                        and flat.get("iss", owner.issuer) == owner.issuer
                        and not owner.done.is_set()
                        and ("code" in flat) != ("error" in flat)
                    ):
                        owner.result = {key: flat[key] for key in ("code", "state", "iss", "error") if key in flat}
                        accepted = True
                except Exception:
                    accepted = False
                body = (
                    b"Signed in. You can close this tab and return to your terminal."
                    if accepted
                    else b"Sign-in callback refused."
                )
                try:
                    self.send_response(200 if accepted else 400)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Referrer-Policy", "no-referrer")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(body)
                finally:
                    # The code is already captured; a browser that disconnects mid-response must not stall sign-in.
                    if accepted:
                        owner.done.set()

        class Server(HTTPServer):
            def server_bind(self):
                TCPServer.server_bind(self)  # literal IP: no reverse DNS
                self.server_name, self.server_port = "127.0.0.1", self.server_address[1]

            def handle_error(self, *_args):
                pass

        try:
            self.server = Server(("127.0.0.1", 0), Handler)
        except OSError:
            raise OidcError("Could not open a loopback port for the sign-in callback.") from None
        self.server.timeout = 0.2
        self.redirect_uri = f"http://127.0.0.1:{self.server.server_port}{LOOPBACK_CALLBACK_PATH}"

        def serve():
            while not self._stop.is_set() and not self.done.is_set():
                self.server.handle_request()

        self.thread = threading.Thread(target=serve, daemon=True, name="oidc-callback")
        self.thread.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self._stop.set()
        self.thread.join(timeout=2)
        self.server.server_close()


__all__ = [
    "AuthorizationRequest",
    "CLI_CLIENT_ID",
    "DEFAULT_SCOPE",
    "DeviceAuthorization",
    "OIDC_ISSUERS",
    "OidcSignIn",
    "OidcError",
    "PATIENT_NATIVE_CLIENT_ID",
    "TokenSet",
    "oidc_issuer",
    "scope_with_organization",
    "token_claims",
    "token_organizations",
]
