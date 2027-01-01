"""Memory-only hosted Patient authorization-code/S256 sign-in.

This obtains Patient authority; AMS still owns identity resolution and binding.
No password grant, saved session, refresh custody or token-exchange retry exists.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import socket
import threading
import time
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import TCPServer
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import jwt
from pydantic import SecretStr

CALLBACK_PATH = "/oauth/callback"
_MAX_RESPONSE = 128 * 1024


class PatientSignInError(ValueError):
    """Fixed public diagnosis; provider responses and authority remain private."""

    def __init__(self):
        super().__init__("Hosted Patient sign-in did not complete. No automatic retry.")


def _issuer(value: str) -> str:
    if not isinstance(value, str) or not value.isascii() or any(ord(c) < 33 or ord(c) == 127 for c in value):
        raise PatientSignInError
    parsed = urlsplit(value)
    if (
        not isinstance(value, str)
        or len(value) > 2048
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or not parsed.hostname
        or not re.fullmatch(r"/realms/[A-Za-z0-9_-]{1,128}", parsed.path)
        or not (parsed.scheme == "https" or (parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "::1"}))
    ):
        raise PatientSignInError
    # Parse the port now; malformed ports must fail before listener/network I/O.
    parsed.port
    return value


def _pairs(values):
    result = {}
    for key, value in values:
        if key in result:
            raise PatientSignInError
        result[key] = value
    return result


def _invalid_constant(_value):
    raise PatientSignInError


class PatientOIDC:
    """One explicit public-client contract; every invocation starts a fresh flow.

    ``open_browser`` is injectable for an application's browser host. It receives
    only an authorization URL, never a password, code verifier or bearer token.
    A loopback HTTP issuer is allowed only for explicitly selected local fixtures.
    """

    def __init__(self, issuer: str, client_id: str, organization: str, *, timeout: float = 180):
        try:
            self.issuer = _issuer(issuer)
            if (
                not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", client_id)
                or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", organization)
                or type(timeout) not in (int, float)
                or not 1 <= timeout <= 300
            ):
                raise PatientSignInError
        except TypeError, ValueError:
            raise PatientSignInError from None
        self.client_id, self.organization, self.timeout = client_id, organization, timeout

    def sign_in(
        self,
        *,
        open_browser: Callable[[str], bool] = webbrowser.open,
        cancelled: Callable[[], bool] = lambda: False,
        http_client: httpx.Client | None = None,
    ) -> SecretStr:
        """Return only a verified Patient access token, discarding other tokens.

        Binding is a separate existing operation. A timed-out code exchange is
        never repeated, and a late/cancelled callback cannot return authority.
        """
        deadline = time.monotonic() + self.timeout

        def remaining():
            if cancelled() or (left := deadline - time.monotonic()) <= 0:
                raise PatientSignInError
            return min(10, left)

        client = http_client or httpx.Client(follow_redirects=False, trust_env=False)
        try:
            metadata = self._json(client, "GET", self.issuer + "/.well-known/openid-configuration", remaining)
            endpoints = {
                "authorization_endpoint": self.issuer + "/protocol/openid-connect/auth",
                "token_endpoint": self.issuer + "/protocol/openid-connect/token",
                "jwks_uri": self.issuer + "/protocol/openid-connect/certs",
            }
            if (
                metadata.get("issuer") != self.issuer
                or any(metadata.get(key) != value for key, value in endpoints.items())
                or "S256" not in metadata.get("code_challenge_methods_supported", [])
                or "code" not in metadata.get("response_types_supported", [])
                or "RS256" not in metadata.get("id_token_signing_alg_values_supported", [])
            ):
                raise PatientSignInError
            verifier, state, nonce = (secrets.token_urlsafe(32) for _ in range(3))
            challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
            with _Callback(
                state, self.issuer, metadata.get("authorization_response_iss_parameter_supported") is True
            ) as callback:
                remaining()
                url = (
                    endpoints["authorization_endpoint"]
                    + "?"
                    + urlencode(
                        {
                            "client_id": self.client_id,
                            "redirect_uri": callback.redirect_uri,
                            "response_type": "code",
                            "response_mode": "query",
                            "scope": "openid profile email organization:" + self.organization,
                            "code_challenge": challenge,
                            "code_challenge_method": "S256",
                            "state": state,
                            "nonce": nonce,
                            "prompt": "login",
                        }
                    )
                )
                browser_failed = threading.Event()

                def launch():
                    try:
                        remaining()
                        if not open_browser(url):
                            browser_failed.set()
                    except Exception:
                        browser_failed.set()

                # OS browser launch must not prevent cancellation/deadline or
                # keep the callback listener alive after a cancelled flow.
                threading.Thread(target=launch, daemon=True, name="patient-oidc-browser").start()
                while not callback.done.wait(min(0.1, remaining())):
                    if browser_failed.is_set():
                        raise PatientSignInError
                remaining()
                if callback.code is None or browser_failed.is_set():
                    raise PatientSignInError
                tokens = self._json(
                    client,
                    "POST",
                    endpoints["token_endpoint"],
                    remaining,
                    data={
                        "grant_type": "authorization_code",
                        "client_id": self.client_id,
                        "redirect_uri": callback.redirect_uri,
                        "code": callback.code,
                        "code_verifier": verifier,
                    },
                )
            remaining()
            if (
                not isinstance(tokens.get("token_type"), str)
                or tokens["token_type"].casefold() != "bearer"
                or type(tokens.get("expires_in")) is not int
                or tokens["expires_in"] <= 0
            ):
                raise PatientSignInError
            jwks = self._json(client, "GET", endpoints["jwks_uri"], remaining)
            identity = self._claims(tokens.get("id_token"), jwks, self.client_id)
            access = self._claims(tokens.get("access_token"), jwks, "patient")
            if (
                not isinstance(identity.get("nonce"), str)
                or not hmac.compare_digest(identity["nonce"], nonce)
                or access["sub"] != identity["sub"]
                or access.get("azp") != self.client_id
                or identity.get("azp", self.client_id) != self.client_id
                or access.get("typ") != "Bearer"
                or access.get("aud") not in ("patient", ["patient"])
                or access.get("organization") != [self.organization]
            ):
                raise PatientSignInError
            if "at_hash" in identity:
                expected = (
                    base64.urlsafe_b64encode(hashlib.sha256(tokens["access_token"].encode()).digest()[:16])
                    .decode()
                    .rstrip("=")
                )
                if not isinstance(identity["at_hash"], str) or not hmac.compare_digest(identity["at_hash"], expected):
                    raise PatientSignInError
            remaining()
            return SecretStr(tokens["access_token"])
        except Exception:
            raise PatientSignInError from None
        finally:
            if http_client is None:
                client.close()

    @staticmethod
    def _json(client, method, url, remaining, **kwargs):
        with client.stream(
            method,
            url,
            timeout=remaining(),
            follow_redirects=False,
            headers={"Accept": "application/json", "Accept-Encoding": "identity"},
            **kwargs,
        ) as response:
            if response.status_code != 200 or response.headers.get("content-encoding", "identity") != "identity":
                raise PatientSignInError
            body = bytearray()
            for chunk in response.iter_bytes():
                remaining()
                body.extend(chunk)
                if len(body) > _MAX_RESPONSE:
                    raise PatientSignInError
            value = json.loads(body, object_pairs_hook=_pairs, parse_constant=_invalid_constant)
            if not isinstance(value, dict):
                raise PatientSignInError
            return value

    def _claims(self, token, jwks, audience):
        if not isinstance(token, str) or not 1 <= len(token) <= 16384:
            raise PatientSignInError
        header = jwt.get_unverified_header(token)
        if (
            header.get("alg") != "RS256"
            or not isinstance(header.get("kid"), str)
            or not 1 <= len(header["kid"]) <= 128
            or header.get("crit")
        ):
            raise PatientSignInError
        keys = jwks.get("keys")
        if not isinstance(keys, list) or not 1 <= len(keys) <= 32:
            raise PatientSignInError
        selected = [key for key in keys if isinstance(key, dict) and key.get("kid") == header["kid"]]
        if (
            len(selected) != 1
            or selected[0].get("kty") != "RSA"
            or selected[0].get("use", "sig") != "sig"
            or selected[0].get("alg", "RS256") != "RS256"
        ):
            raise PatientSignInError
        if (
            not isinstance(selected[0].get("n"), str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{342,1366}", selected[0]["n"])
            or not isinstance(selected[0].get("e"), str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,8}", selected[0]["e"])
        ):
            raise PatientSignInError
        key = jwt.PyJWK.from_dict(selected[0], algorithm="RS256").key
        if not 2048 <= key.key_size <= 8192:
            raise PatientSignInError
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=audience,
            issuer=self.issuer,
            options={"require": ["iss", "sub", "aud", "iat", "exp"]},
            leeway=5,
        )
        if (
            type(claims["iat"]) is not int
            or type(claims["exp"]) is not int
            or claims["exp"] <= claims["iat"]
            or not isinstance(claims["sub"], str)
            or not 1 <= len(claims["sub"]) <= 255
        ):
            raise PatientSignInError
        return claims


class _Callback:
    """One bounded, literal-loopback callback. Request targets are never logged."""

    def __init__(self, state, issuer, require_issuer):
        self.state, self.issuer, self.require_issuer = state, issuer, require_issuer
        self.code = None
        self.done, self.stop = threading.Event(), threading.Event()
        self.active = None

    def __enter__(self):
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                self.request.settimeout(0.5)
                super().setup()

            def log_message(self, *_args):
                pass

            def do_GET(self):
                accepted = False
                try:
                    parsed = urlsplit(self.path)
                    values = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=8, strict_parsing=True)
                    if (
                        len(self.path) > 8192
                        or parsed.path != CALLBACK_PATH
                        or parsed.scheme
                        or parsed.netloc
                        or parsed.fragment
                        or self.headers.get_all("Host") != [f"127.0.0.1:{owner.server.server_port}"]
                        or any(len(v) != 1 for v in values.values())
                        or set(values)
                        - {"state", "code", "iss", "session_state", "error", "error_description", "error_uri"}
                        or not hmac.compare_digest(values.get("state", [""])[0], owner.state)
                        or (owner.require_issuer and values.get("iss") != [owner.issuer])
                        or ("iss" in values and values["iss"] != [owner.issuer])
                        or owner.done.is_set()
                        or owner.stop.is_set()
                    ):
                        raise PatientSignInError
                    if "error" not in values:
                        code = values.get("code", [""])[0]
                        if not re.fullmatch(r"[A-Za-z0-9._~+-]{1,4096}", code):
                            raise PatientSignInError
                        owner.code = code
                    elif "code" in values:
                        raise PatientSignInError
                    accepted = True
                except Exception:
                    pass
                self.send_response(200 if accepted else 400)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    self.wfile.write(b"Return to your terminal." if accepted else b"Sign-in callback refused.")
                    self.wfile.flush()
                finally:
                    if accepted:
                        owner.done.set()

            def do_POST(self):
                self.send_error(405, "Method refused")

        class Server(HTTPServer):
            def server_bind(self):
                # The callback is a literal IP, so do not perform reverse DNS.
                TCPServer.server_bind(self)
                self.server_name, self.server_port = "127.0.0.1", self.server_address[1]

            def get_request(self):
                request, address = super().get_request()
                owner.active = request
                if owner.stop.is_set():
                    request.close()
                    raise OSError("Callback closed")
                return request, address

            def handle_error(self, *_args):
                pass  # Never log request targets, codes or upstream diagnostics.

        self.server = Server(("127.0.0.1", 0), Handler)
        self.server.timeout = 0.1
        self.redirect_uri = f"http://127.0.0.1:{self.server.server_port}{CALLBACK_PATH}"

        def serve():
            while not self.stop.is_set():
                self.server.handle_request()

        self.thread = threading.Thread(target=serve, daemon=True, name="patient-oidc-callback")
        self.thread.start()
        return self

    def __exit__(self, *_args):
        self.stop.set()
        if self.active is not None:
            try:
                self.active.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.active.close()
        self.thread.join(timeout=1)
        self.server.server_close()
        self.code = None
