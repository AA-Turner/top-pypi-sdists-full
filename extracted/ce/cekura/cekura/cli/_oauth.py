"""OAuth Authorization Code + PKCE loopback flow for CLI login."""

from __future__ import annotations

import base64
import hashlib
import http.server
import secrets
import socket
import threading
import webbrowser
from typing import Dict
from urllib.parse import parse_qs, urlencode, urlparse

import httpx


class OAuthError(Exception):
    pass


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(32)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .rstrip(b"=")
        .decode()
    )
    return verifier, challenge


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def run_oauth_flow(api_url: str, timeout: int = 300) -> Dict[str, str]:
    """
    Run browser-based OAuth Authorization Code + PKCE flow.
    Opens the user's browser, starts a loopback callback server, and
    exchanges the authorization code for access + refresh tokens.

    Returns the token response dict: {access_token, refresh_token, expires_in, ...}
    Raises OAuthError or TimeoutError on failure.
    """
    port = _find_free_port()
    redirect_uri = f"http://127.0.0.1:{port}/callback"
    verifier, challenge = _pkce_pair()
    state = secrets.token_urlsafe(16)

    result: Dict[str, str] = {}
    server_done = threading.Event()

    class _CallbackHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            qs = parse_qs(urlparse(self.path).query)
            result["code"] = (qs.get("code") or [None])[0]
            result["error"] = (qs.get("error") or [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            if result.get("code"):
                body = b"<html><body><h2>Login successful! You can close this tab.</h2></body></html>"
            else:
                body = b"<html><body><h2>Login failed. Please return to your terminal.</h2></body></html>"
            self.wfile.write(body)
            server_done.set()

        def log_message(self, *args: object) -> None:
            pass

    server = http.server.HTTPServer(("127.0.0.1", port), _CallbackHandler)
    thread = threading.Thread(target=server.serve_forever)
    thread.daemon = True
    thread.start()

    params = urlencode({
        "response_type": "code",
        # Fixed first-party client_id so the consent page can brand the login
        # as "Cekura CLI" (loopback redirects are otherwise unidentifiable).
        "client_id": "cekura-cli",
        "redirect_uri": redirect_uri,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
    })
    authorize_url = f"{api_url.rstrip('/')}/user/oauth/authorize?{params}"
    webbrowser.open(authorize_url)

    completed = server_done.wait(timeout=timeout)
    server.shutdown()

    if not completed:
        raise TimeoutError("Browser login timed out after 5 minutes. Please try again.")

    if result.get("error"):
        raise OAuthError(f"Authorization failed: {result['error']}")

    code = result.get("code")
    if not code:
        raise OAuthError("No authorization code received from callback.")

    resp = httpx.post(
        f"{api_url.rstrip('/')}/user/oauth/token",
        json={
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": redirect_uri,
        },
        timeout=30,
    )
    if resp.status_code != 200:
        raise OAuthError(f"Token exchange failed ({resp.status_code}): {resp.text[:200]}")

    return resp.json()


def refresh_oauth_token(api_url: str, refresh_token: str) -> Dict[str, str]:
    """
    Exchange a refresh token for a new access + refresh token pair.
    Returns the token response dict.
    Raises OAuthError on failure.
    """
    resp = httpx.post(
        f"{api_url.rstrip('/')}/user/oauth/token",
        json={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
        timeout=30,
    )
    if resp.status_code != 200:
        raise OAuthError(f"Token refresh failed ({resp.status_code}): {resp.text[:200]}")

    return resp.json()
