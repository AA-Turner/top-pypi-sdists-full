"""`cmpnd login` / `cmpnd logout` — obtain and store an API key.

Default flow is a loopback redirect (gh / flyctl pattern): the CLI binds a
random local port, opens the browser to the session-gated ``/cli/auth``
approval page, the user approves against their existing session, and the
server 302s back to ``http://127.0.0.1:<port>/callback?state=...&code=...``
with a short-lived code. The CLI swaps that code for the API key at
``/api/v1/auth/cli/exchange``. ``--with-token`` is the headless fallback.

``--admin`` asks the approval page for the admin scope group on top of the
default key scopes. serve grants it only to a platform admin and refuses anyone
else in the browser, so an operator runs with ordinary privilege by default and
opts into admin authority per key.
"""

from __future__ import annotations

import getpass
import secrets
import socket
import sys
import threading
import urllib.parse
import webbrowser
from argparse import ArgumentParser, _SubParsersAction
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Callable

import httpx

from ... import _http
from .. import api_client, credentials

LOOPBACK_TIMEOUT_SECONDS = 180

# The ``scope`` value the approval page reads as "add the admin scope group".
ADMIN_SCOPE_GROUP = "admin"

_SUCCESS_HTML = b"""<!doctype html>
<html><head><title>cmpnd CLI</title>
<style>body{font-family:system-ui,sans-serif;max-width:32rem;margin:4rem auto;padding:0 1rem;color:#111}
h1{font-size:1.25rem}.ok{color:#047857}</style></head>
<body><h1 class="ok">Logged in.</h1>
<p>You can close this tab and return to the terminal.</p></body></html>
"""

_ERROR_HTML = b"""<!doctype html>
<html><head><title>cmpnd CLI</title></head>
<body><h1>Request rejected</h1>
<p>State token did not match. Close this tab and try <code>cmpnd login</code> again.</p>
</body></html>
"""


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    login_p = subparsers.add_parser("login", help="Authenticate and store an API key")
    login_p.add_argument(
        "--with-token",
        action="store_true",
        help="Skip the browser flow; paste an existing API key instead",
    )
    login_p.add_argument(
        "--no-browser",
        action="store_true",
        help="Print the auth URL instead of opening a browser (still runs loopback server)",
    )
    login_p.add_argument(
        "--admin",
        action="store_true",
        help="Mint a key that also carries the platform admin scopes (platform admins only)",
    )
    login_p.add_argument(
        "--org",
        help="Mint the key for this organization (slug or id) instead of your active one",
    )
    login_p.add_argument(
        "--no-skill",
        action="store_true",
        help="Skip the offer to install the Cmpnd skill for your coding agents",
    )
    login_p.set_defaults(func=handle_login, _skip_resolve_config=True)

    logout_p = subparsers.add_parser("logout", help="Remove every stored API key for the current endpoint")
    logout_p.set_defaults(func=handle_logout, _skip_resolve_config=True)


class _CallbackServer(HTTPServer):
    """HTTPServer extended with the per-flow state the handler reads/writes."""

    expected_state: str = ""
    captured_code: str | None = None


class _CallbackHandler(BaseHTTPRequestHandler):
    server_version = "cmpnd-cli/1"

    @property
    def cb_server(self) -> _CallbackServer:
        # Narrow the inherited `server` attribute via a typed accessor so
        # attribute reads/writes go through a checked path.
        assert isinstance(self.server, _CallbackServer)
        return self.server

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - stdlib signature
        # Suppress the default stderr access log so we don't leak the
        # exchange code in the query string into terminal output.
        return

    def do_GET(self) -> None:  # noqa: N802 - stdlib signature
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/callback":
            self.send_response(404)
            self.end_headers()
            return

        params = urllib.parse.parse_qs(parsed.query)
        state = (params.get("state") or [""])[0]
        code = (params.get("code") or [""])[0]

        if not state or not secrets.compare_digest(state, self.cb_server.expected_state) or not code:
            self.send_response(400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(_ERROR_HTML)
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(_SUCCESS_HTML)
        self.cb_server.captured_code = code


def _run_browser_flow(
    endpoint: str,
    *,
    open_url: Callable[[str], bool] = webbrowser.open,
    print_fn: Callable[[str], None] = lambda s: print(s, file=sys.stderr),
    no_browser: bool = False,
    timeout_seconds: int = LOOPBACK_TIMEOUT_SECONDS,
    exchange_fn: Callable[[str, str], str] | None = None,
    admin: bool = False,
    org: str | None = None,
) -> str:
    """Run the loopback redirect flow; return the captured API key.

    The server redirects with a short-lived exchange ``code`` (not the
    credential itself) so the raw API key never appears in a "Redirected to"
    log line. The CLI POSTs the code to ``/api/v1/auth/cli/exchange`` to swap
    it for the real key — the stateless exchange leg lives on the versioned
    API while the approval page stays on the session-gated ``/cli/auth``.

    ``org`` asks the approval page for a key bound to that organization; the
    server mints it only for an org the signed-in user is a member of.

    The injectable ``open_url`` / ``print_fn`` / ``exchange_fn`` keep this
    drivable from tests without a real browser or HTTP round-trip.

    ``admin`` sends ``scope=admin``, which serve answers by minting the default
    key scopes plus the admin scope group, for a platform admin only.
    """
    state = secrets.token_urlsafe(32)
    hostname = socket.gethostname() or "unknown"

    server = _CallbackServer(("127.0.0.1", 0), _CallbackHandler)
    server.expected_state = state
    server.captured_code = None
    port = server.server_address[1]

    query = {
        "callback": f"http://127.0.0.1:{port}/callback",
        "state": state,
        "hostname": hostname,
    }
    if admin:
        query["scope"] = ADMIN_SCOPE_GROUP
    if org:
        query["org"] = org
    auth_url = f"{endpoint.rstrip('/')}/cli/auth?" + urllib.parse.urlencode(query)

    serve_thread = threading.Thread(target=server.serve_forever, daemon=True)
    serve_thread.start()

    try:
        if no_browser:
            print_fn(f"Open this URL in a browser to log in:\n  {auth_url}")
        else:
            print_fn(f"Opening {endpoint} in your browser...")
            opened = False
            try:
                opened = open_url(auth_url)
            except Exception:
                opened = False
            if not opened:
                print_fn(f"Could not launch a browser. Open this URL manually:\n  {auth_url}")

        # Wait for the callback handler to set captured_code, or for the
        # deadline to elapse. Done via short polled joins so a Ctrl-C
        # propagates promptly.
        deadline = timeout_seconds
        step = 0.25
        elapsed = 0.0
        while elapsed < deadline:
            if server.captured_code:
                break
            serve_thread.join(timeout=step)
            elapsed += step

        code = server.captured_code
    finally:
        server.shutdown()
        server.server_close()

    if not code:
        hint = "If the machine has no browser, re-run with --no-browser or --with-token."
        if admin:
            # serve refuses a non-admin's --admin request on the page itself,
            # so from here that refusal looks like a callback that never came.
            hint = (
                "If the browser refused the request, your account is not a platform admin: "
                "run cmpnd login without --admin. " + hint
            )
        raise api_client.CliError(f"Timed out waiting for browser approval. {hint}")

    exchange = exchange_fn or _exchange_code
    return exchange(endpoint, code)


def _exchange_code(endpoint: str, code: str) -> str:
    """Swap a one-time login ``code`` for the real API key.

    The exchange endpoint is unauthenticated (the code itself is the
    bearer); the server consumes the code on read so it cannot be replayed.
    ``ApiClient`` needs an API key, which this request exists to get, so it
    posts through the SDK's own client instead. That client sends the
    release's ``User-Agent``, so the server can count which release logged in.
    """
    url = f"{endpoint.rstrip('/')}/api/v1/auth/cli/exchange"
    try:
        with _http.new_client(headers={"Accept": "application/json"}, timeout=30) as client:
            response = client.post(url, json={"code": code})
    except httpx.HTTPError as exc:
        raise api_client.CliError(f"Failed to exchange login code: {exc}") from exc
    if response.status_code >= 400:
        detail = _http.server_detail(response) or f"HTTP {response.status_code}"
        raise api_client.CliError(f"Failed to exchange login code: {detail}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise api_client.CliError(f"Failed to exchange login code: {exc}") from exc
    token = payload.get("api_key") if isinstance(payload, dict) else None
    if not isinstance(token, str) or not token:
        raise api_client.CliError("Exchange response did not include an api_key.")
    return token


def _verify_and_store(
    endpoint: str, api_key: str, requested_org: str | None = None, *, admin: bool = False
) -> dict[str, Any]:
    client = api_client.ApiClient(api_key, endpoint)
    info = client.get("/api/v1/auth/me")  # raises CliError on 401, etc.
    if admin:
        _require_admin_scopes(client, info)
    # Store the key under the org it is bound to, beside any key already
    # stored for another org, and make it the active one.
    org = info.get("organization") if isinstance(info, dict) else None
    org = org if isinstance(org, dict) else {}
    org_id = org.get("id")
    name = org.get("name")
    slug = org.get("slug")
    if requested_org and requested_org not in (org_id, slug):
        raise api_client.CliError(
            f"The key is bound to {name or org_id or 'another organization'}, not '{requested_org}'. "
            "Nothing was stored."
        )
    credentials.save(
        endpoint,
        api_key,
        org_id=org_id if isinstance(org_id, str) and org_id else None,
        org_name=name if isinstance(name, str) else None,
        org_slug=slug if isinstance(slug, str) else None,
    )
    return info


def _require_admin_scopes(client: api_client.ApiClient, info: dict[str, Any]) -> None:
    """Refuse an ``--admin`` key that came back without admin scopes.

    serve releases independently of the CLI, and a serve without the ``scope``
    parameter on its approval page ignores it and mints an ordinary key. That
    key passes ``/auth/me``, so without this check the CLI would report an admin
    login, store a key every ``cmpnd admin`` call then refuses with 401, and
    replace whatever key this endpoint had stored before. So read the scopes
    back, and when no admin scope is there, revoke the key just minted and store
    nothing. Any admin scope is enough to tell the two serves apart: an ordinary
    login never carries one.
    """
    key = (info or {}).get("api_key") or {}
    scopes = key.get("scopes") or []
    if any(isinstance(s, str) and s.startswith("admin:") for s in scopes):
        return
    key_id = key.get("id")
    revoked = False
    if isinstance(key_id, str) and key_id:
        try:
            client.delete(f"/api/v1/auth/api-keys/{urllib.parse.quote(key_id, safe='')}")
            revoked = True
        except api_client.CliError:
            revoked = False
    cleanup = (
        "The key it minted has been revoked."
        if revoked
        else "Revoke the key it minted on the account page's API keys list."
    )
    raise api_client.CliError(
        "The server minted a key without admin scopes, so this serve does not support "
        "cmpnd login --admin yet (it needs a serve release that supports admin login). "
        f"{cleanup} Nothing was stored; any key saved for this endpoint is unchanged."
    )


def handle_login(_unused_client: api_client.ApiClient | None, args: Any) -> None:
    endpoint = api_client.resolve_endpoint(args)
    api_client.require_home_org(endpoint)
    admin = getattr(args, "admin", False)

    if getattr(args, "with_token", False):
        if admin:
            raise api_client.CliError(
                "--admin applies to the browser flow; a pasted key keeps the scopes it was minted with."
            )
        if sys.stdin.isatty():
            token = getpass.getpass("Paste API key (input hidden): ").strip()
        else:
            token = sys.stdin.read().strip()
        if not token:
            raise api_client.CliError("No API key provided.")
    else:
        token = _run_browser_flow(
            endpoint,
            no_browser=getattr(args, "no_browser", False),
            admin=admin,
            org=getattr(args, "org", None),
        )

    info = _verify_and_store(endpoint, token, getattr(args, "org", None), admin=admin)
    org = (info or {}).get("organization") or {}
    user = (info or {}).get("user") or {}
    who = user.get("email") or user.get("name") or "(unknown user)"
    where = org.get("name") or "(unknown org)"
    print(f"Logged in as {who} @ {where}")
    print(f"Stored at {credentials.credentials_path()}")

    # The skill offer comes after the login succeeds, and asks before it looks
    # for agents. A key piped into --with-token leaves no terminal to ask on,
    # so that path gets the one-line pointer instead.
    from ..skill import offer

    offer.offer_after_login(
        no_skill=getattr(args, "no_skill", False),
        stdin=sys.stdin,
        stdout=sys.stdout,
    )


def handle_logout(_unused_client: api_client.ApiClient | None, args: Any) -> None:
    endpoint = api_client.resolve_endpoint(args)
    api_client.require_home_org(endpoint)
    if credentials.clear(endpoint):
        print(f"Removed stored credentials for {endpoint}")
    else:
        print(f"No stored credentials for {endpoint}")
