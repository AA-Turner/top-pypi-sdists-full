"""Client-side helper for SSH-into-task debug over WebSocket.

The *pod-side* server (a pure-Python asyncssh server + an in-process
WebSocket->ssh bridge) lives in flyte core (``flyte._debug.ssh``) because it runs
inside the task image — asyncssh is a flyte runtime dependency, so the default
image already carries it (no apt ``openssh-server`` needed). This
module is the *client* half: given an already-running debug action (launched
with the ``_F_E_SSH`` / ``_F_SSH_PK`` env vars), it resolves the per-pod
``:6060`` route, mints (and caches) a Bearer token for the OAuth2 ingress, and
renders the ``~/.ssh/config`` block + headers file the desktop uses.

It lives in flyteplugins-union (not core) because getting through the
Cloudflare/Envoy OAuth2 ingress requires Union's auth machinery (and, optionally,
a dedicated API key). The matching client transport is the bundled
``flyteplugins.union.ws_proxy`` / the ``flyte-ws-proxy`` console script (a
standard-WebSocket stdio proxy).

```
desktop ssh -> _ws_proxy (ProxyCommand) -> wss:// -> Cloudflare
   -> Envoy (per-pod :6060 route) -> pod: ws bridge -> 127.0.0.1:2222 asyncssh
```
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional
from urllib.parse import urlparse

from flyte._logging import logger
from flyte.syncify import syncify

from flyteplugins.union.utils._ssh_debug import DebugRunTerminalError

if TYPE_CHECKING:
    from flyte.remote._action import ActionDetails

# A dedicated, auto-managed keypair for ssh-into-task debug. Created lazily on
# first use so users never run `ssh-keygen` themselves. Separate from the user's
# personal ~/.ssh keys on purpose (throwaway, debug-only).
DEBUG_KEY_DIR = Path.home() / ".flyte" / "ssh-debug"
DEBUG_KEY_PATH = DEBUG_KEY_DIR / "id_ed25519"
DEFAULT_IDENTITY_FILE = str(DEBUG_KEY_PATH)

# Cache for the minted Bearer so we don't re-mint a token on every connect.
BEARER_CACHE_PATH = DEBUG_KEY_DIR / "bearer.json"
# Stored encoded API-key (client credentials) for the optional user-specific,
# long-lived auth path. Reused across sessions; re-created if deleted server-side.
API_KEY_PATH = DEBUG_KEY_DIR / "api-key"
DEFAULT_API_KEY_NAME = "flyte-ssh-debug"

# Custom-context key used to record the ssh Host alias on a debug run (propagation/record only;
# the alias actually used to build the ssh-config is threaded locally — see _debug.debug).
SSH_HOST_NAME_CONTEXT_KEY = "ssh-host-name"


def _jwt_exp(token: str) -> Optional[int]:
    """Best-effort decode of a JWT's ``exp`` (epoch seconds); None if not a JWT."""
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return int(json.loads(base64.urlsafe_b64decode(payload)).get("exp"))
    except Exception:
        return None


def _read_cached_bearer(endpoint: str, min_ttl: int = 120) -> Optional[str]:
    """Return a cached Bearer for *endpoint* if it still has > min_ttl seconds left."""
    try:
        d = json.loads(BEARER_CACHE_PATH.read_text())
    except Exception:
        return None
    if d.get("endpoint") != endpoint:
        return None
    token, exp = d.get("token"), d.get("exp") or 0
    if token and exp - time.time() > min_ttl:
        return token
    return None


def _write_cached_bearer(endpoint: str, token: str) -> None:
    try:
        DEBUG_KEY_DIR.mkdir(parents=True, exist_ok=True)
        BEARER_CACHE_PATH.write_text(json.dumps({"endpoint": endpoint, "token": token, "exp": _jwt_exp(token) or 0}))
        BEARER_CACHE_PATH.chmod(0o600)
    except Exception as e:
        logger.debug(f"Could not cache bearer: {e}")


def ensure_debug_keypair() -> tuple[str, str]:
    """Ensure the auto-managed debug keypair exists; return (private_key_path, public_key).

    Generates an ed25519 keypair at ``~/.flyte/ssh-debug/id_ed25519`` the first
    time, then reuses it. The public key is what gets injected into the run
    (``_F_SSH_PK``); the private key is what ``flyte debug`` authenticates
    with. Idempotent.
    """
    DEBUG_KEY_DIR.mkdir(parents=True, exist_ok=True)
    pub_path = DEBUG_KEY_PATH.with_suffix(".pub")
    if not DEBUG_KEY_PATH.exists() or not pub_path.exists():
        subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-f", str(DEBUG_KEY_PATH), "-N", "", "-q", "-C", "flyte-ssh-debug"],
            check=True,
            capture_output=True,
        )
    DEBUG_KEY_PATH.chmod(0o600)
    return str(DEBUG_KEY_PATH), pub_path.read_text().strip()


def launch_env(extra: Optional[dict] = None) -> dict:
    """Env vars to enable ssh-debug on a run, with the debug pubkey auto-injected.

    Use with the run launcher so users don't manage keys or env vars::

        run = flyte.with_runcontext(env_vars=SSHDebug.launch_env()).run(task)
        info = SSHDebug.connect(run.name)   # uses the same auto-managed key
    """
    _, pubkey = ensure_debug_keypair()
    env = {
        "_F_E_SSH": "1",  # flip the a0 entrypoint into ssh-debug mode
        "_F_SSH_PK": pubkey,  # authorize the auto-managed debug key
        "_F_E_VS": "True",  # also flag debug so the cluster surfaces the :6060 route
    }
    if extra:
        env.update(extra)
    return env


# Pod-side loopback sshd address the in-pod WS bridge forwards to. Kept in
# sync with flyte._debug.constants.{SSHD_BIND_HOST,SSHD_PORT} but inlined here so
# the union plugin never imports brand-new flyte internals at module load (an
# older flyte on PATH would otherwise break *every* union command on import).
SSHD_BIND_HOST = "127.0.0.1"
SSHD_PORT = 2222


def _extract_ide_uri(details: "ActionDetails") -> Optional[str]:
    """Return the ``IDE`` TaskLog URI from an action's attempts, or None.

    Unlike the code-server path (``_extract_vscode_uri``), we do NOT require the
    log's ``ready`` flag: that flag is flipped by the cluster's code-server HTTP
    health probe, which never goes green for a raw ssh server. The route link
    itself is present as soon as the debug pod is scheduled, so we return it and
    let the ssh connection itself be the readiness check. A ``ready``
    log still wins if one is present.
    """
    from flyteidl2.core.execution_pb2 import TaskLog

    fallback: Optional[str] = None
    for attempt in details.pb2.attempts:
        for log in attempt.log_info:
            if log.link_type == TaskLog.LinkType.IDE and log.uri:
                if log.ready:
                    return log.uri
                fallback = fallback or log.uri
    return fallback


def _build_full_url(endpoint: str, uri: str) -> str:
    """Resolve a TaskLog URI to a full https URL.

    The IDE log ``uri`` may be absolute (``https://oc-production.dp.<tenant>/…``,
    a per-pod dataplane host distinct from the control-plane endpoint) or a
    relative path. Absolute URIs are returned as-is; relative ones are joined
    onto the control-plane endpoint's host.
    """
    if uri.startswith(("http://", "https://")):
        return uri
    parsed = urlparse(endpoint)
    if parsed.scheme == "dns":
        domain = parsed.path.lstrip("/")
    else:
        domain = parsed.netloc or parsed.path
    domain = domain.split(":")[0]
    return f"https://{domain}{uri}"


def _https_to_wss(url: str) -> str:
    """Convert an ``https://`` (or ``http://``) debug route into a ``wss://`` URL."""
    if url.startswith("https://"):
        return "wss://" + url[len("https://") :]
    if url.startswith("http://"):
        return "ws://" + url[len("http://") :]
    return url


async def _wait_until_serving(
    wss_url: str,
    headers: dict,
    *,
    deadline: float,
    poll_interval: float,
    terminal_check=None,
) -> None:
    """Poll the dataplane WS route until it actually completes the upgrade handshake.

    The IDE route *link* appears as soon as the debug pod is scheduled, but the per-pod
    sshd + Envoy ``:6060`` route returns 404 until it is live — so a connect attempt right
    after the link appears fails. Here we attempt the real WebSocket handshake and treat a
    404/5xx/network error as "still starting" and retry; a 401/403 is surfaced immediately
    (an auth problem, not a timing one). Returns once the route upgrades (HTTP 101).
    """
    import httpx
    from httpx_ws import WebSocketUpgradeError, aconnect_ws

    last = "404"
    while True:
        # Bail out the moment the action goes terminal — no point probing a dead pod.
        if terminal_check is not None:
            await terminal_check()
        try:
            async with httpx.AsyncClient(headers=headers, timeout=httpx.Timeout(None, connect=15.0)) as client:
                async with aconnect_ws(wss_url, client=client):
                    return  # 101 — the route is serving
        except WebSocketUpgradeError as e:
            code = e.response.status_code
            if code in (401, 403):
                raise PermissionError(
                    f"WS upgrade rejected ({code}); the Bearer token is invalid or expired. "
                    "Try --refresh-token (or --api-key for a long-lived session)."
                ) from e
            last = str(code)
        except (httpx.HTTPError, OSError) as e:
            last = type(e).__name__
        if asyncio.get_event_loop().time() >= deadline:
            raise TimeoutError(
                f"Debug route did not start serving in time (last status: {last}); "
                "the pod may still be pulling its image / starting sshd. Re-run to keep waiting."
            )
        await asyncio.sleep(poll_interval)


def _ws_proxy_command() -> str:
    """How to invoke the stdio<->WS proxy in an ssh ProxyCommand.

    Prefer the absolute path to the installed ``flyte-ws-proxy`` console script
    (PATH-independent — ssh runs the ProxyCommand via a bare shell). Fall back to
    ``<python> -m flyteplugins.union.ws_proxy`` if the script isn't found.
    """
    import os
    import sys

    bindir = os.path.dirname(sys.executable)
    for cand in ("flyte-ws-proxy", "flyte-ws-proxy.exe"):
        path = os.path.join(bindir, cand)
        if os.path.exists(path):
            return path
    return f"{sys.executable} -m flyteplugins.union.ws_proxy"


def build_ssh_config_block(
    wss_url: str,
    *,
    user: str = "root",
    identity_file: str = DEFAULT_IDENTITY_FILE,
    http_headers_file: Optional[str] = None,
    host_alias: str = "flyte-debug",
) -> str:
    """Return a ready-to-paste ``~/.ssh/config`` block for ssh-into-task.

    The ProxyCommand runs the bundled ``flyte-ws-proxy`` (stdio<->WebSocket)
    which wraps the ssh stream in a standard WebSocket to *wss_url* (the per-pod
    debug route). The pod terminates that WebSocket and bridges it to its in-pod
    asyncssh server on ``127.0.0.1:2222``.

    We use a standard WebSocket (not wstunnel) because the dataplane rewrites the
    request path, which would clobber wstunnel's path-encoded addressing.

    If the tenant ingress is OAuth2-protected, pass *http_headers_file* — a file
    holding the static upgrade header(s) (e.g. ``Authorization: Bearer <token>``);
    the proxy sends them on the WS upgrade so the secret never lands in ``ps`` or
    ``~/.ssh/config``.
    """
    headers_arg = f" --http-headers-file {http_headers_file}" if http_headers_file else ""
    proxy = f"{_ws_proxy_command()} {wss_url}{headers_arg}"
    return (
        f"Host {host_alias}\n"
        f"  User {user}\n"
        f"  IdentityFile {identity_file}\n"
        f"  ProxyCommand {proxy}\n"
        "  StrictHostKeyChecking no\n"
        "  UserKnownHostsFile /dev/null\n"
        "  ServerAliveInterval 30\n"
    )


def write_headers_file(bearer_token: str, path: Optional[str] = None) -> str:
    """Write an HTTP-headers file carrying the Bearer token for the WS upgrade.

    The file is created 0600 so the token stays out of ``ps`` and the ssh
    config. Returns the file path. Format is one ``Header: value`` per line.
    """
    if path is None:
        fd, path = tempfile.mkstemp(prefix="flyte-ssh-debug-", suffix=".headers")
        os.close(fd)
    with open(path, "w") as f:
        f.write(f"Authorization: Bearer {bearer_token}\n")
    os.chmod(path, 0o600)
    return path


@syncify
async def ensure_debug_api_key(name: str = DEFAULT_API_KEY_NAME) -> str:
    """Ensure a dedicated, long-lived API key (client credentials) exists; return it encoded.

    Reuses the locally-stored key if it still exists server-side (verified with
    ``ApiKey.get`` — the "api-key get to check for existence" path). Otherwise
    creates a fresh one and stores it 0600. Use this for headless, reusable auth
    that doesn't expire mid-session like an interactive user JWT.

    Async under the hood (``ApiKey.get.aio`` / ``ApiKey.create.aio``) so it is safe to
    call from code that already runs on the syncify loop thread — e.g. the body of
    ``SSHDebug.connect`` — where the blocking ``ApiKey.get()`` / ``ApiKey.create()``
    wrappers would trip syncify's deadlock guard. Sync callers can still call it directly
    (``SSHDebug.ensure_api_key()``); async callers use ``.aio()``.
    """
    from flyte.remote._client.auth._auth_utils import decode_api_key

    from flyteplugins.union.remote import ApiKey

    if API_KEY_PATH.exists():
        enc = API_KEY_PATH.read_text().strip()
        try:
            _, client_id, _, _ = decode_api_key(enc)
            await ApiKey.get.aio(client_id=client_id)  # raises if the key was deleted server-side
            return enc
        except Exception:
            logger.info("Stored ssh-debug api-key missing/invalid server-side; creating a new one.")

    key = await ApiKey.create.aio(name=name)
    enc = key.encoded_credentials
    DEBUG_KEY_DIR.mkdir(parents=True, exist_ok=True)
    API_KEY_PATH.write_text(enc)
    API_KEY_PATH.chmod(0o600)
    logger.info(f"Created ssh-debug api-key {name!r} (client_id={key.client_id}).")
    return enc


def _session_authenticator(endpoint: str):
    """Authenticator for the active interactive session (PKCE/DeviceFlow/…)."""
    from flyte._initialize import get_client
    from flyte.remote._client.auth._authenticators.factory import get_async_authenticator
    from flyte.remote._client.auth._client_config import RemoteClientConfigStore

    sc = get_client().session_config
    auth_kwargs = getattr(sc, "auth_kwargs", None) or {}
    return get_async_authenticator(
        endpoint=sc.endpoint,
        cfg_store=RemoteClientConfigStore(sc.endpoint, http_client=sc.http_client),
        **dict(auth_kwargs),
    )


async def _api_key_authenticator(endpoint: str):
    """Client-credentials authenticator backed by the dedicated debug API key."""
    from flyte.remote._client.auth._auth_utils import decode_api_key
    from flyte.remote._client.auth._authenticators.factory import get_async_authenticator
    from flyte.remote._client.auth._client_config import RemoteClientConfigStore

    enc = await ensure_debug_api_key.aio()
    ep, client_id, client_secret, _org = decode_api_key(enc)
    return get_async_authenticator(
        endpoint=ep,
        cfg_store=RemoteClientConfigStore(ep),
        auth_type="ClientSecret",
        client_id=client_id,
        client_secret=client_secret,
        client_credentials_secret=client_secret,
    )


def _creds_token(authenticator, min_ttl: int = 120) -> Optional[str]:
    """Return the authenticator's *cached* access token if still valid (no network)."""
    creds = authenticator.get_credentials()
    token = getattr(creds, "access_token", None) if creds else None
    if not token:
        return None
    exp = _jwt_exp(token)
    if exp is None or exp - time.time() > min_ttl:  # opaque token -> assume usable
        return token
    return None


async def get_bearer_token(*, use_api_key: bool = False, force: bool = False) -> Optional[str]:
    """Return a Bearer token for the ingress, reusing a cached one when possible.

    Resolution order (unless *force*): on-disk bearer cache -> the authenticator's
    cached credentials (no network) -> a fresh refresh. With *use_api_key*, the
    token is minted from a dedicated long-lived API key (client credentials)
    rather than the interactive session, so it survives across logins.
    """
    from flyte._initialize import ensure_client, get_client

    ensure_client()
    endpoint = get_client().endpoint

    if not force:
        cached = _read_cached_bearer(endpoint)
        if cached:
            return cached

    authenticator = await _api_key_authenticator(endpoint) if use_api_key else _session_authenticator(endpoint)
    token = _creds_token(authenticator)
    if not token:
        await authenticator.refresh_credentials()
        token = _creds_token(authenticator, min_ttl=0)
    if token:
        _write_cached_bearer(endpoint, token)
    return token


@dataclass
class SSHDebug:
    """Resolved SSH-into-task connect info for a running debug action."""

    run_name: str
    action_name: str
    wss_url: str
    ssh_config: str
    host_alias: str
    headers_file: Optional[str] = None

    # Convenience re-exports so callers only need the SSHDebug class.
    ensure_keypair = staticmethod(ensure_debug_keypair)
    launch_env = staticmethod(launch_env)
    ensure_api_key = staticmethod(ensure_debug_api_key)

    @classmethod
    @syncify
    async def connect(
        cls,
        run_name: str,
        action_name: str = "a0",
        *,
        user: str = "root",
        identity_file: Optional[str] = None,
        host_alias: str = "flyte-debug",
        use_api_key: bool = False,
        refresh_token: bool = False,
        headers_file: Optional[str] = None,
        timeout: float = 300.0,
        poll_interval: float = 3.0,
        wait_for_route: bool = True,
    ) -> "SSHDebug":
        """Resolve connect info for a running ssh-debug action.

        Polls the action until its ``:6060`` IDE route appears, mints (or reuses a cached)
        Bearer token for the ingress, writes the headers file, and (when *wait_for_route*)
        probes the route until it actually completes the WebSocket handshake — so the printed
        ssh-config works on the first connect instead of 404-ing while the pod boots. Finally
        renders the ssh-config block. *identity_file* defaults to the auto-managed
        ``~/.flyte/ssh-debug/id_ed25519`` (created on launch).

        :raises TimeoutError: if the debug route never becomes ready.
        """
        identity_file = identity_file or DEFAULT_IDENTITY_FILE
        from flyte._initialize import ensure_client, get_client
        from flyte.remote._action import ActionDetails

        ensure_client()
        endpoint = get_client().endpoint

        async def _raise_if_terminal(details) -> None:
            # aborted / failed / succeeded / timed-out -> the pod is gone; don't try to connect.
            if details.done():
                raise DebugRunTerminalError(run_name, action_name, str(details.phase))

        deadline = asyncio.get_event_loop().time() + timeout
        uri: Optional[str] = None
        while True:
            details = await ActionDetails.get.aio(run_name=run_name, name=action_name)
            await _raise_if_terminal(details)
            uri = _extract_ide_uri(details)
            if uri:
                break
            if asyncio.get_event_loop().time() >= deadline:
                raise TimeoutError(
                    f"Timed out after {timeout:.0f}s waiting for the debug route on {run_name}/{action_name}."
                )
            await asyncio.sleep(poll_interval)

        wss_url = _https_to_wss(_build_full_url(endpoint, uri))

        # Stable headers-file path keyed by host alias: re-running `flyte debug
        # <run>` overwrites it with a fresh token, so an existing ~/.ssh/config
        # ProxyCommand (which points at this path) picks up the new token without
        # needing --write-config again. That's what makes "just reconnect" work.
        if headers_file is None:
            safe_alias = "".join(c if (c.isalnum() or c in "-_") else "_" for c in host_alias)
            DEBUG_KEY_DIR.mkdir(parents=True, exist_ok=True)
            headers_file = str(DEBUG_KEY_DIR / f"{safe_alias}.headers")

        token = await get_bearer_token(use_api_key=use_api_key, force=refresh_token)
        resolved_headers_file: Optional[str] = None
        if token:
            resolved_headers_file = write_headers_file(token, path=headers_file)
        else:
            logger.warning("No Bearer token resolved; the WS upgrade will 401. Try --refresh-token or re-login.")

        # The IDE link appears when the pod is scheduled, but the route 404s until sshd is up.
        # Probe the real handshake so the printed ssh-config works immediately (needs the token).
        if wait_for_route and token:
            auth = {"Authorization": f"Bearer {token}"}

            async def _terminal_check() -> None:
                await _raise_if_terminal(await ActionDetails.get.aio(run_name=run_name, name=action_name))

            await _wait_until_serving(
                wss_url, auth, deadline=deadline, poll_interval=poll_interval, terminal_check=_terminal_check
            )

        ssh_config = build_ssh_config_block(
            wss_url,
            user=user,
            identity_file=identity_file,
            http_headers_file=resolved_headers_file,
            host_alias=host_alias,
        )
        return cls(
            run_name=run_name,
            action_name=action_name,
            wss_url=wss_url,
            ssh_config=ssh_config,
            host_alias=host_alias,
            headers_file=resolved_headers_file,
        )
