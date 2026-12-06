"""Interactive OAuth 2.0 sign-in for the CLI, built on Authlib.

This replaces oauth2client's OAuth2WebServerFlow and tools.run_flow. The grant
is authorization code with PKCE. The redirect is caught by a loopback listener
on localhost:4200-4201 and answered with a small "you can close this tab" page;
on a machine without a browser the URL is printed and the redirect URL, or just
the code, is pasted back.

Endpoints come from the issuer's OpenID Connect discovery document when it
publishes one that names the same issuer, and fall back to the historical
<issuer>/auth and <issuer>/token.

OAuth2Credential serialises to the shape the CLI already stores, so an existing
encrypted session keeps working and upgrading does not force a re-login.
"""

import json
import os
import sys
import threading
import time
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import jwt
import requests
from authlib.common.security import generate_token
from authlib.integrations.base_client.errors import OAuthError
from authlib.integrations.requests_client import OAuth2Session

CALLBACK_HOST = "localhost"
# The loopback ports and the redirect URI must match what the identity
# provider registers for the client. Dex compares the URI exactly, so the
# trailing slash is part of the registration: the builtin CLI clients register
# http://localhost:4200/ and http://localhost:4201/ and nothing else.
CALLBACK_PORTS = (4200, 4201)
DEFAULT_REDIRECT_URI = "http://{}:{}/".format(CALLBACK_HOST, CALLBACK_PORTS[0])
CALLBACK_TIMEOUT = 300
DISCOVERY_TIMEOUT = 5
TOKEN_TIMEOUT = 30
EXPIRY_LEEWAY = 30
USER_AGENT = "agilicus-sdk"


class LoginError(Exception):
    """A sign-in could not be completed."""


class LoginCancelled(LoginError):
    """The user interrupted sign-in."""


def _verify(cacert):
    """Turn the CLI's cacert setting into a requests verify value."""
    return cacert if isinstance(cacert, str) else True


def _can_open_browser():
    browser = os.environ.get("BROWSER", "").lower()
    if browser == "none":
        return False
    if browser:
        return True
    if sys.platform in ("darwin", "win32"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def discover(issuer, cacert=None):
    """Return the authorization and token endpoints for the issuer."""
    base = issuer.rstrip("/")
    try:
        response = requests.get(
            base + "/.well-known/openid-configuration",
            timeout=DISCOVERY_TIMEOUT,
            verify=_verify(cacert),
            headers={"User-Agent": USER_AGENT},
        )
        if response.status_code == 200:
            document = response.json()
            document_issuer = (document.get("issuer") or base).rstrip("/")
            authorization_endpoint = document.get("authorization_endpoint")
            token_endpoint = document.get("token_endpoint")
            if document_issuer == base and authorization_endpoint and token_endpoint:
                return authorization_endpoint, token_endpoint
    except (requests.RequestException, ValueError):
        pass
    return base + "/auth", base + "/token"


def _format_expiry(expires_at):
    if expires_at is None:
        return None
    return datetime.fromtimestamp(float(expires_at), tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def _parse_expiry(value):
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None
    return parsed.replace(tzinfo=timezone.utc).timestamp()


def _oauth_error_message(exc):
    description = getattr(exc, "description", None)
    error = getattr(exc, "error", None) or str(exc)
    if description:
        return "{}: {}".format(error, description)
    return error


class OAuth2Credential:
    """A signed-in user, serialised into the CLI's encrypted store."""

    def __init__(
        self,
        access_token=None,
        refresh_token=None,
        token_response=None,
        expires_at=None,
        scopes=None,
        client_id=None,
        auth_uri=None,
        token_uri=None,
    ):
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.token_response = token_response or {}
        self.expires_at = expires_at
        self.scopes = list(scopes or [])
        self.client_id = client_id
        self.auth_uri = auth_uri
        self.token_uri = token_uri
        self.store = None

    def set_store(self, store):
        self.store = store

    @property
    def id_token(self):
        return self.token_response.get("id_token")

    @property
    def access_token_expired(self):
        if not self.access_token or self.expires_at is None:
            return True
        return time.time() >= (self.expires_at - EXPIRY_LEEWAY)

    def update_from_token_response(self, token):
        token = dict(token)
        merged = dict(self.token_response or {})
        merged.update(token)
        self.token_response = merged
        if token.get("access_token"):
            self.access_token = token["access_token"]
        if token.get("refresh_token"):
            self.refresh_token = token["refresh_token"]
        expires_at = token.get("expires_at")
        if expires_at is None and token.get("expires_in") is not None:
            try:
                expires_at = time.time() + int(token["expires_in"])
            except (TypeError, ValueError):
                expires_at = None
        if expires_at is not None:
            self.expires_at = float(expires_at)

    def refresh(self, cacert=None):
        if not self.refresh_token:
            raise LoginError("this session has no refresh token; sign in again")
        if not self.token_uri:
            raise LoginError("this session has no token endpoint; sign in again")
        session = OAuth2Session(
            client_id=self.client_id,
            token={
                "access_token": self.access_token,
                "refresh_token": self.refresh_token,
                "token_type": "Bearer",
                "expires_at": self.expires_at,
            },
            headers={"User-Agent": USER_AGENT},
        )
        try:
            token = session.refresh_token(
                self.token_uri,
                refresh_token=self.refresh_token,
                verify=_verify(cacert),
                timeout=TOKEN_TIMEOUT,
            )
        except OAuthError as exc:
            raise LoginError(_oauth_error_message(exc)) from exc
        except requests.RequestException as exc:
            raise LoginError(
                "could not reach the token endpoint {}: {}".format(self.token_uri, exc)
            ) from exc
        self.update_from_token_response(token)
        return self

    def to_dict(self):
        return {
            "_module": "agilicus.oauth_flow",
            "_class": "OAuth2Credential",
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_expiry": _format_expiry(self.expires_at),
            "token_response": self.token_response,
            "scopes": self.scopes,
            "client_id": self.client_id,
            "auth_uri": self.auth_uri,
            "token_uri": self.token_uri,
        }

    def to_json(self):
        return json.dumps(self.to_dict())

    @classmethod
    def from_dict(cls, data):
        return cls(
            access_token=data.get("access_token"),
            refresh_token=data.get("refresh_token"),
            token_response=data.get("token_response") or {},
            expires_at=_parse_expiry(data.get("expires_at", data.get("token_expiry"))),
            scopes=data.get("scopes"),
            client_id=data.get("client_id"),
            auth_uri=data.get("auth_uri"),
            token_uri=data.get("token_uri"),
        )

    @classmethod
    def from_json(cls, value):
        return cls.from_dict(json.loads(value))

    @classmethod
    def from_token_response(
        cls, token, client_id=None, auth_uri=None, token_uri=None, scopes=None
    ):
        credential = cls(
            client_id=client_id,
            auth_uri=auth_uri,
            token_uri=token_uri,
            scopes=scopes,
        )
        credential.update_from_token_response(token)
        return credential


class _CallbackHandler(BaseHTTPRequestHandler):
    server_version = "agilicus-cli"

    def do_GET(self):
        request = urlparse(self.path)
        if request.path not in ("", "/"):
            self._respond(404, "Not found", "This is not the sign-in callback.")
            return
        params = {key: values[0] for key, values in parse_qs(request.query).items()}
        if "code" not in params and "error" not in params:
            self._respond(
                400,
                "Waiting for sign-in",
                "Finish signing in in the browser tab that opened.",
            )
            return
        self.server.oauth_result.update(params)
        self.server.oauth_event.set()
        self._respond(
            200, "Signed in", "You can close this tab and return to the terminal."
        )

    def _respond(self, status, title, message):
        body = (
            '<!doctype html><html><head><meta charset="utf-8">'
            "<title>{0}</title></head>"
            '<body style="font-family: system-ui, sans-serif; margin: 4rem auto; '
            'max-width: 32rem; text-align: center;">'
            "<h1>{0}</h1><p>{1}</p></body></html>"
        ).format(title, message)
        body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


class _CallbackServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address):
        super().__init__(address, _CallbackHandler)
        self.oauth_result = {}
        self.oauth_event = threading.Event()


def _start_callback_server(ports):
    last_error = None
    for port in ports:
        try:
            server = _CallbackServer((CALLBACK_HOST, port))
        except OSError as exc:
            last_error = exc
            continue
        threading.Thread(
            target=server.serve_forever,
            kwargs={"poll_interval": 0.1},
            daemon=True,
        ).start()
        return server
    raise LoginError(
        "no free localhost port for the sign-in callback ({}): {}. Free one of "
        "them, or sign in with --noauth-local-webserver.".format(
            ", ".join(str(port) for port in ports), last_error
        )
    )


def _identity(credential):
    id_token = credential.id_token
    if not id_token:
        return None
    try:
        claims = jwt.decode(
            id_token,
            algorithms=["RS256", "ES256"],
            options={"verify_signature": False},
        )
    except Exception:
        return None
    return claims.get("email") or claims.get("preferred_username") or claims.get("name")


def _sign_in_message(credential):
    identity = _identity(credential)
    if identity:
        return "Signed in as {}.".format(identity)
    return "Signed in."


def sign_in(
    issuer,
    client_id,
    scopes,
    cacert=None,
    local_webserver=None,
    timeout=CALLBACK_TIMEOUT,
    out=None,
    browser_opener=None,
    prompt=None,
):
    """Run the authorization-code flow and return an OAuth2Credential.

    local_webserver is True to force the loopback listener, False for the
    paste-the-code flow, and None to decide from the environment.
    """
    out = out if out is not None else sys.stderr
    issuer = issuer.rstrip("/")
    auth_uri, token_uri = discover(issuer, cacert=cacert)

    opener = browser_opener or webbrowser.open
    if local_webserver is None:
        local_webserver = browser_opener is not None or _can_open_browser()

    server = None
    try:
        if local_webserver:
            server = _start_callback_server(CALLBACK_PORTS)
            redirect_uri = "http://{}:{}/".format(CALLBACK_HOST, server.server_port)
        else:
            redirect_uri = DEFAULT_REDIRECT_URI

        session = OAuth2Session(
            client_id=client_id,
            scope=list(scopes),
            redirect_uri=redirect_uri,
            code_challenge_method="S256",
            headers={"User-Agent": USER_AGENT},
        )
        code_verifier = generate_token(48)
        authorization_url, state = session.create_authorization_url(
            auth_uri, code_verifier=code_verifier
        )

        print("Signing in to {}".format(issuer), file=out)
        if local_webserver:
            print("Opening your browser to complete sign-in.", file=out)
            try:
                opened = opener(authorization_url)
            except Exception:
                opened = False
            if not opened:
                print("Could not open a browser. Visit:", file=out)
                print("  {}".format(authorization_url), file=out)
                print(
                    "If the browser is on another machine, forward "
                    "localhost:{} to this one.".format(server.server_port),
                    file=out,
                )
                print(file=out)
        else:
            print("Open this URL in a browser to sign in:", file=out)
            print(file=out)
            print("  {}".format(authorization_url), file=out)
            print(file=out)
            print(
                "After signing in the browser is sent to a localhost address "
                "that may not load; paste that address, or the code in it.",
                file=out,
            )
            print(file=out)

        code = _obtain_code(
            server=server,
            state=state,
            timeout=timeout,
            out=out,
            prompt=prompt or input,
        )

        try:
            token = session.fetch_token(
                token_uri,
                code=code,
                code_verifier=code_verifier,
                grant_type="authorization_code",
                verify=_verify(cacert),
                timeout=TOKEN_TIMEOUT,
            )
        except OAuthError as exc:
            raise LoginError(_oauth_error_message(exc)) from exc
        except requests.RequestException as exc:
            raise LoginError(
                "could not reach the token endpoint {}: {}".format(token_uri, exc)
            ) from exc

        credential = OAuth2Credential.from_token_response(
            token,
            client_id=client_id,
            auth_uri=auth_uri,
            token_uri=token_uri,
            scopes=scopes,
        )
        print(_sign_in_message(credential), file=out)
        return credential
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()


def _obtain_code(server, state, timeout, out, prompt):
    if server is not None:
        try:
            completed = server.oauth_event.wait(timeout)
        except KeyboardInterrupt as exc:
            raise LoginCancelled("sign-in cancelled") from exc
        if not completed:
            raise LoginError(
                "timed out after {} seconds waiting for the browser".format(int(timeout))
            )
        params = dict(server.oauth_result)
        _raise_for_error(params)
        _check_state(params.get("state"), state)
        code = params.get("code")
        if not code:
            raise LoginError("the browser did not return an authorization code")
        return code

    while True:
        try:
            pasted = prompt("Paste the redirect URL, or just the code: ").strip()
        except EOFError as exc:
            raise LoginError(
                "cannot read the sign-in code: no terminal is available to paste "
                "into. Run the command interactively, or forward localhost:4200 "
                "and pass --auth-local-webserver."
            ) from exc
        except KeyboardInterrupt as exc:
            raise LoginCancelled("sign-in cancelled") from exc
        if not pasted:
            continue
        code, returned_state = _parse_pasted(pasted)
        _check_state(returned_state, state)
        if code:
            return code
        print("That did not contain an authorization code; try again.", file=out)


def _parse_pasted(pasted):
    if pasted.startswith("http://") or pasted.startswith("https://"):
        params = {
            key: values[0] for key, values in parse_qs(urlparse(pasted).query).items()
        }
        _raise_for_error(params)
        return params.get("code"), params.get("state")
    return pasted, None


def _raise_for_error(params):
    error = params.get("error")
    if not error:
        return
    description = params.get("error_description")
    if description:
        raise LoginError("sign-in failed: {} ({})".format(error, description))
    raise LoginError("sign-in failed: {}".format(error))


def _check_state(returned, expected):
    if returned and expected and returned != expected:
        raise LoginError(
            "the sign-in response did not match this request (state mismatch)"
        )
