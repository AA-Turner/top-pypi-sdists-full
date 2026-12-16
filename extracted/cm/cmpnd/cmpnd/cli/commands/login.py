"""`cmpnd login` / `cmpnd logout` — obtain and store an API key.

`cmpnd login` runs a device sign-in, on the model of RFC 8628 (OAuth device
authorization grant), so it needs no browser on this machine. It starts a
sign-in at ``POST /api/v1/auth/device-sign-ins``, prints a link and a short
code, and polls ``POST /api/v1/auth/cli/exchange`` until a person opens the
link in any browser, on any device, and approves. The exchange then answers
the key, once, with its user and org, and the CLI stores it. An agent hands
the link and the code to its person and waits; nothing on this machine has to
take a browser redirect.

``--admin`` asks for the admin scope group on top of the default key scopes.
serve grants it only to a platform admin, so an operator runs with ordinary
privilege by default and opts into admin authority per key. ``--with-token``
stores a key the user already has.
"""

from __future__ import annotations

import getpass
import json
import os
import socket
import sys
import time
import urllib.parse
import webbrowser
from argparse import ArgumentParser, _SubParsersAction
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TextIO

import httpx

from cmpnd_ingest import retry
from cmpnd_ingest.endpoints import Endpoints, PlatformAddressesRefused, PlatformAddressesUnavailable

from ... import _http
from .. import api_client, credentials

START_PATH = "/api/v1/auth/device-sign-ins"
EXCHANGE_PATH = "/api/v1/auth/cli/exchange"

# The ``scope_group`` value serve reads as "add the admin scope group".
ADMIN_SCOPE_GROUP = "admin"

# RFC 8628 section 3.5: a client that gets slow_down adds five seconds to its
# interval. serve sends the raised interval too, and the CLI keeps the larger.
SLOW_DOWN_STEP_SECONDS = 5.0

# The exchange's answers that end a sign-in without a key.
_FINAL_REFUSALS = frozenset({"access_denied", "expired_token", "device_code_not_found"})

_LOGIN_AGAIN = _http.Remedy(steps=(_http.RemedyStep(kind="command", command="cmpnd login"),))


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    login_p = subparsers.add_parser(
        "login",
        help="Authenticate and store an API key",
        description=(
            "Print a link and a code, and wait while a person opens the link in a browser on any device "
            "and approves. Then store the API key for this endpoint."
        ),
    )
    login_p.add_argument(
        "--with-token",
        action="store_true",
        help="Store an API key you already have, read from stdin, instead of signing in",
    )
    login_p.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not try to open the link in a browser on this machine",
    )
    login_p.add_argument(
        "--admin",
        action="store_true",
        help="Ask for a key that also has the platform admin scopes (platform admins only)",
    )
    login_p.add_argument(
        "--org",
        help="Ask for a key for this organization (slug or id) instead of the one you choose when approving",
    )
    login_p.add_argument(
        "--no-skill",
        action="store_true",
        help="Skip the offer to install the Cmpnd skill for your coding agents",
    )
    login_p.add_argument(
        "--json",
        action="store_true",
        help=("Print JSON lines: the link and code as soon as the sign-in starts, then the result. Never prompts."),
    )
    login_p.set_defaults(func=handle_login, _skip_resolve_config=True)

    logout_p = subparsers.add_parser("logout", help="Remove every stored API key for the current endpoint")
    logout_p.set_defaults(func=handle_logout, _skip_resolve_config=True)


@dataclass(frozen=True)
class DeviceSignIn:
    """A started sign-in. ``device_code`` is the CLI's secret; ``link`` and
    ``user_code`` are for the person."""

    device_code: str
    user_code: str
    link: str
    expires_in: float
    interval: float


@dataclass(frozen=True)
class SignedIn:
    """The exchange's answer for an approved sign-in."""

    api_key: str
    key_name: str
    user_id: str
    user_email: str
    org_id: str
    org_name: str
    org_slug: str


def _refusal(response: httpx.Response, message: str) -> api_client.CliError:
    """An error for a refused request, with serve's code, values and remedy."""
    body = _json_body(response)
    code = body.get("error_code")
    return api_client.CliError(
        message,
        status_code=response.status_code,
        error_code=code if isinstance(code, str) else None,
        detail=body,
        retry_after=retry.retry_after_seconds(response),
    )


def _json_body(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _url(endpoints: Endpoints, path: str, what: str) -> str:
    """The URL of ``POST path``, or a CLI error when the platform's addresses cannot be learned."""
    try:
        return endpoints.url("POST", path)
    except PlatformAddressesRefused as exc:
        raise api_client.CliError(f"Could not {what}: {exc}", status_code=401) from exc
    except PlatformAddressesUnavailable as exc:
        raise api_client.CliError(f"Could not {what}: {exc}") from exc


def _post(client: httpx.Client, url: str, body: dict[str, Any], what: str) -> httpx.Response:
    try:
        return client.post(url, json=body)
    except httpx.HTTPError as exc:
        raise api_client.CliError(f"Could not {what}: {exc}") from exc


def start_sign_in(
    client: httpx.Client, endpoints: Endpoints, *, hostname: str, admin: bool = False, org: str | None = None
) -> DeviceSignIn:
    """Start a device sign-in on the API address and return what the CLI keeps and shows.

    serve names the link, a web page, on its public origin. A serve with no public
    origin configured answers a path, which the CLI completes with the app address.
    """
    body: dict[str, Any] = {"hostname": hostname}
    if admin:
        body["scope_group"] = ADMIN_SCOPE_GROUP
    if org:
        body["org"] = org
    response = _post(client, _url(endpoints, START_PATH, "start the sign-in"), body, "start the sign-in")
    if response.status_code >= 400:
        detail = _http.server_detail(response) or f"HTTP {response.status_code}"
        raise _refusal(response, f"Could not start the sign-in: {detail}")
    answer = _json_body(response)
    device_code, user_code = answer.get("device_code"), answer.get("user_code")
    link = answer.get("verification_uri_complete")
    if not (isinstance(device_code, str) and isinstance(user_code, str) and isinstance(link, str)):
        raise api_client.CliError("The server's answer to the sign-in start had no device code, code or link.")
    return DeviceSignIn(
        device_code=device_code,
        user_code=user_code,
        link=urllib.parse.urljoin(endpoints.app + "/", link),
        expires_in=float(answer.get("expires_in") or 600),
        interval=float(answer.get("interval") or 5),
    )


def poll_for_key(
    client: httpx.Client,
    endpoints: Endpoints,
    sign_in: DeviceSignIn,
    *,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> SignedIn:
    """Poll the exchange on the API address until the sign-in is approved, refused or expired.

    Each wait is the sign-in's interval, raised by the ``Retry-After`` or
    ``interval`` an answer names, and by five seconds on slow_down. A server
    or proxy failure (502, 503, 504, or no answer) waits and polls again: a
    poll changes nothing until the approval, and a lost answer to the poll that
    claimed the key ends as device_code_not_found, which says to run
    ``cmpnd login`` again.
    """
    url = _url(endpoints, EXCHANGE_PATH, "finish the sign-in")
    interval = sign_in.interval
    deadline = clock() + sign_in.expires_in
    while True:
        sleep(interval)
        if clock() > deadline:
            raise api_client.CliError(
                "The sign-in expired before anyone approved it.",
                error_code="expired_token",
                remedy=_LOGIN_AGAIN,
            )
        try:
            response = client.post(url, json={"device_code": sign_in.device_code})
        except httpx.HTTPError:
            continue
        if response.status_code == 200:
            return _signed_in(response)
        body = _json_body(response)
        code = body.get("error_code")
        hinted = max(retry.retry_after_seconds(response) or 0.0, _number(body.get("interval")))
        if code == "authorization_pending":
            interval = max(interval, hinted)
            continue
        if code == "slow_down":
            interval = max(interval + SLOW_DOWN_STEP_SECONDS, hinted)
            continue
        if code in _FINAL_REFUSALS:
            raise _refusal(response, _final_message(code, _http.server_detail(response)))
        if retry.is_retryable(response):
            interval = max(interval, hinted)
            continue
        detail = _http.server_detail(response) or f"HTTP {response.status_code}"
        raise _refusal(response, f"Could not finish the sign-in: {detail}")


def _number(value: object) -> float:
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else 0.0


def _final_message(code: object, detail: str) -> str:
    if code == "access_denied":
        return "The sign-in was denied, so no key was stored."
    if code == "expired_token":
        return "The sign-in expired before anyone approved it."
    return f"The sign-in is no longer waiting: {detail or 'it was used or it expired'}."


def _signed_in(response: httpx.Response) -> SignedIn:
    body = _json_body(response)
    key = body.get("api_key")
    if not isinstance(key, str) or not key:
        raise api_client.CliError("The server's answer to the sign-in had no API key.")
    user = _object(body.get("user"))
    org = _object(body.get("org"))

    def text(d: dict[str, Any], k: str) -> str:
        v = d.get(k)
        return v if isinstance(v, str) else ""

    return SignedIn(
        api_key=key,
        key_name=text(body, "key_name"),
        user_id=text(user, "id"),
        user_email=text(user, "email"),
        org_id=text(org, "id"),
        org_name=text(org, "name"),
        org_slug=text(org, "slug"),
    )


def _object(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _can_open_a_browser(stdout: TextIO, environ: dict[str, str] | os._Environ[str]) -> bool:
    """Whether this looks like a person's desktop, where a browser opens beside
    the terminal. On a server or in a container ``webbrowser`` may start a text
    browser inside the terminal instead, so the CLI tries only on macOS,
    Windows, or a Linux session with a display."""
    if not stdout.isatty() or environ.get("CI"):
        return False
    if sys.platform in ("darwin", "win32"):
        return True
    return bool(environ.get("DISPLAY") or environ.get("WAYLAND_DISPLAY"))


def _show(sign_in: DeviceSignIn, stdout: TextIO, *, as_json: bool) -> None:
    """Print the link and the code before the CLI blocks.

    Text is stable lines an agent can read: ``Link:`` and ``Code:`` first, then
    a sentence for the person. ``--json`` prints one JSON object on one line.
    """
    if as_json:
        stdout.write(
            json.dumps(
                {
                    "status": "pending",
                    "verification_uri_complete": sign_in.link,
                    "user_code": sign_in.user_code,
                    "expires_in": int(sign_in.expires_in),
                    "interval": int(sign_in.interval),
                }
            )
            + "\n"
        )
    else:
        minutes = max(1, round(sign_in.expires_in / 60))
        stdout.write(
            f"Link: {sign_in.link}\n"
            f"Code: {sign_in.user_code}\n"
            f"Open the link in a browser on any device, check that it shows the code {sign_in.user_code}, "
            f"and approve. The link expires in {minutes} minutes.\n"
            "Waiting for approval...\n"
        )
    stdout.flush()


def run_device_sign_in(
    endpoints: Endpoints,
    *,
    admin: bool = False,
    org: str | None = None,
    no_browser: bool = False,
    as_json: bool = False,
    stdout: TextIO | None = None,
    open_url: Callable[[str], bool] = webbrowser.open,
    environ: dict[str, str] | os._Environ[str] = os.environ,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> SignedIn:
    """Start a sign-in, show its link and code, and poll until it ends.

    It never prompts. On a desktop terminal it also opens the link, as a
    convenience it never depends on.
    """
    out = stdout or sys.stdout
    hostname = socket.gethostname() or "unknown"
    # The sign-in runs on the API address. The link it prints is a page on the app address.
    with _http.new_client(headers={"Accept": "application/json"}, timeout=30) as client:
        sign_in = start_sign_in(client, endpoints, hostname=hostname, admin=admin, org=org)
        _show(sign_in, out, as_json=as_json)
        if not no_browser and not as_json and _can_open_a_browser(out, environ):
            try:
                open_url(sign_in.link)
            except Exception:
                pass
        return poll_for_key(client, endpoints, sign_in, sleep=sleep, clock=clock)


def _store(endpoint: str, signed_in: SignedIn, *, admin: bool) -> None:
    # serve approves an --admin sign-in only for a platform admin, so a key that
    # arrives from one carries the admin scopes. The mark records that fact for
    # the CLI to list `cmpnd admin`; a plain sign-in stores none.
    credentials.save(
        endpoint,
        signed_in.api_key,
        org_id=signed_in.org_id or None,
        org_name=signed_in.org_name or None,
        org_slug=signed_in.org_slug or None,
        admin=admin,
    )


def _verify_and_store(endpoints: Endpoints, api_key: str, requested_org: str | None = None) -> dict[str, Any]:
    """Check a pasted key with ``/api/v1/auth/me`` and store it under its org and the platform's address."""
    endpoint = endpoints.app
    client = api_client.ApiClient(api_key, endpoints)
    info = client.get("/api/v1/auth/me")  # raises CliError on 401, etc.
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
    # The platform may state other addresses for this key: learn them now.
    endpoints.with_key(api_key).refresh()
    return info


@dataclass(frozen=True)
class _LoggedIn:
    who: str
    where: str
    org: dict[str, Any]
    user: dict[str, Any]


def _login_with_pasted_key(endpoints: Endpoints, args: Any, *, admin: bool, as_json: bool) -> _LoggedIn:
    if admin:
        raise api_client.CliError("--admin applies to signing in; a pasted key keeps the scopes it was created with.")
    if sys.stdin.isatty():
        if as_json:
            # --json never prompts, and a terminal has no key to read without one.
            raise api_client.CliError(
                "--json reads the key from standard input and never prompts. "
                "Pipe the key in, or leave --json out to paste it.",
                error_code="api_key_not_piped",
            )
        token = getpass.getpass("Paste API key (input hidden): ").strip()
    else:
        token = sys.stdin.read().strip()
    if not token:
        raise api_client.CliError("No API key provided.", error_code="api_key_missing")
    info = _verify_and_store(endpoints, token, getattr(args, "org", None))
    org = (info or {}).get("organization") or {}
    user = (info or {}).get("user") or {}
    return _LoggedIn(
        who=user.get("email") or user.get("name") or "(unknown user)",
        where=org.get("name") or "(unknown org)",
        org={"id": org.get("id"), "name": org.get("name"), "slug": org.get("slug")},
        user={"id": user.get("id"), "email": user.get("email")},
    )


def _login_through_the_link(endpoints: Endpoints, args: Any, *, admin: bool, as_json: bool) -> _LoggedIn:
    signed_in = run_device_sign_in(
        endpoints,
        admin=admin,
        org=getattr(args, "org", None),
        no_browser=getattr(args, "no_browser", False),
        as_json=as_json,
    )
    _store(endpoints.app, signed_in, admin=admin)
    # The platform may state other addresses for this key: learn them now.
    endpoints.with_key(signed_in.api_key).refresh()
    return _LoggedIn(
        who=signed_in.user_email or "(unknown user)",
        where=signed_in.org_name or "(unknown org)",
        org={"id": signed_in.org_id, "name": signed_in.org_name, "slug": signed_in.org_slug},
        user={"id": signed_in.user_id, "email": signed_in.user_email},
    )


def _print_json_failure(err: api_client.CliError) -> None:
    out: dict[str, Any] = {"status": "failed", "error": str(err), "error_code": err.error_code}
    if err.remedy is not None:
        out["remedy"] = err.remedy.as_json()
    print(json.dumps(out), flush=True)
    err._cmpnd_json_reported = True


def handle_login(_unused_client: api_client.ApiClient | None, args: Any) -> None:
    endpoints = api_client.resolve_endpoints(args)
    endpoint = endpoints.app
    admin = getattr(args, "admin", False)
    as_json = getattr(args, "json", False)

    # Under --json every path ends with one JSON line that says how the login
    # went, so the whole command runs inside the handlers below: the home-org
    # check, either way of signing in, and saving the key.
    try:
        api_client.require_home_org(endpoint)
        if getattr(args, "with_token", False):
            logged_in = _login_with_pasted_key(endpoints, args, admin=admin, as_json=as_json)
        else:
            logged_in = _login_through_the_link(endpoints, args, admin=admin, as_json=as_json)
    except KeyboardInterrupt:
        if as_json:
            print(json.dumps({"status": "interrupted", "error_code": "interrupted"}), flush=True)
        raise
    except api_client.CliError as err:
        if as_json:
            _print_json_failure(err)
        raise
    except OSError as os_err:
        if not as_json:
            raise
        # The key could not be saved. Report it as the command's answer, and
        # leave through the error path that exits non-zero without a traceback.
        failure = api_client.CliError(
            f"Could not save the API key at {credentials.credentials_path()}: {os_err}",
            error_code="credentials_not_saved",
        )
        _print_json_failure(failure)
        raise failure from os_err
    who, where = logged_in.who, logged_in.where
    org_json, user_json = logged_in.org, logged_in.user

    if as_json:
        print(
            json.dumps(
                {
                    "status": "approved",
                    "user": user_json,
                    "org": org_json,
                    "credentials_path": str(credentials.credentials_path()),
                }
            ),
            flush=True,
        )
        return
    print(f"Logged in as {who} @ {where}")
    print(f"Stored at {credentials.credentials_path()}")

    # The skill offer comes after the login succeeds, and asks before it looks
    # for agents. With no terminal to ask on, it prints a one-line pointer.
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
