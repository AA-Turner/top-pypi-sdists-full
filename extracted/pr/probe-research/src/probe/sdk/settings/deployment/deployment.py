"""A self-hosted server's own addresses, as it gives them (`contracts/probe_contracts/deployment`).

Never asked of our own service: its addresses are built in (`../hosted.py`). Saved in `deployments.json` beside the
machine id, one entry a server, so a job and every hook read it with no request; pi reads the same file
(`core/deployment.ts`). Only a command a person or an agent runs asks (`update_deployment`).
"""

from __future__ import annotations

import http.client
import json
import re
import time
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.machine_slot import DEPLOYMENTS_FILENAME, SELF_HOSTED_OPERATOR, is_our_address
from probe.foundation.server_messages.server_messages import DOCS_URL_PREFIX
from probe.generated.api_paths import DEPLOYMENT
from probe.generated.units import BYTES_PER_KIB

from ... import errors
from ..hosted import SUPPORT_CONTACT

#: `operator` of the hosted service, said through a proxy before it (`Operator.HOSTED`).
_HOSTED_OPERATOR = "hosted"
#: Who to write to about a server of their own that names nobody.
OWN_SUPPORT_CONTACT = "whoever runs your Probe server"
FILENAME = DEPLOYMENTS_FILENAME
#: A saved answer older than this is asked for again.
MAX_AGE_S = 3600.0
TIMEOUT_S = 5.0
_MAX_BYTES = 64 * BYTES_PER_KIB
#: The newest few servers are kept.
_MAX_SERVERS = 16


#: What git may fetch for a server (`contracts` `_PluginUrl`: never `ext::`, which runs a command), or a folder here.
_PLUGIN_URL = re.compile(r"((https?|ssh|file)://|git@[A-Za-z0-9][A-Za-z0-9.-]*:|/)[A-Za-z0-9@%:._~/+-]+")
_PLUGIN_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/+-]*")
_INDEX_URL = re.compile(r"https?://[A-Za-z0-9][A-Za-z0-9.-]*(:\d{1,5})?(/[A-Za-z0-9._~/-]*)?")


@dataclass(frozen=True)
class PluginSource:
    """Where a self-hosted server's people take the agents' plugins from: a git address or a folder on this computer,
    at `ref` (None: its main branch, or the folder as it is)."""

    url: str
    ref: str | None = None


class DeploymentUnreachable(errors.TransportError):
    """The person's own server did not answer, and nothing it said before is saved."""


@dataclass(frozen=True)
class Deployment:
    """Where a self-hosted server's MCP and dashboard are; None: it has none (the feature is off there), or never
    said. Not `is_self_hosted`: a proxy before ours, or it has no such page."""

    server: str
    is_self_hosted: bool = False
    mcp_url: str | None = None
    dashboard_url: str | None = None
    support_contact: str | None = None
    docs_url: str | None = None
    #: Where the CLI and the SDK are installed from; None: where they always were.
    python_index: str | None = None
    plugins: PluginSource | None = None


def load_deployment(server: str) -> Deployment | None:
    """What `server` last said, however long ago; None for ours, and for one never asked. No request."""
    if is_our_address(server):
        return None
    entry = _load_servers().get(_get_server_key(server))
    return _read_document(server, entry.get("document")) if isinstance(entry, dict) else None


def get_deployment(server: str, max_age_s: float | None = None) -> Deployment | None:
    """What `server` says: the saved answer while it is fresh (`max_age_s`, else MAX_AGE_S), else a new one, else the
    saved one when the server does not answer. None for ours. Raises DeploymentUnreachable when there is neither."""
    if is_our_address(server):
        return None
    entry = _load_servers().get(_get_server_key(server))
    entry = entry if isinstance(entry, dict) else None
    asked_at = entry.get("fetched_at") if entry else None
    if isinstance(asked_at, (int, float)) and 0 <= time.time() - asked_at < (MAX_AGE_S if max_age_s is None else max_age_s):
        return _read_document(server, entry.get("document"))
    try:
        document = _fetch_document(server)
    # A timeout and a refused redirect are OSError.
    except (OSError, ValueError, RecursionError, http.client.HTTPException) as exc:
        if entry:
            return _read_document(server, entry.get("document"))
        from ..ca_bundle import describe_untrusted
        from ..hosted import remove_url_login

        if (untrusted := describe_untrusted(server, exc)) is not None:
            raise DeploymentUnreachable(untrusted) from exc
        raise DeploymentUnreachable(
            f"cannot reach your Probe server at {remove_url_login(server) or 'the address this computer has'} "
            f"({_get_reason(exc)}). Check the address and your network, then run this again.") from exc
    _save_document(server, document)
    return _read_document(server, document)


def update_deployment(server: str, max_age_s: float | None = None) -> Deployment | None:
    """`get_deployment` for a step that goes on without it (an install, a sign-in): the saved copy or None instead of
    a refusal."""
    try:
        return get_deployment(server, max_age_s)
    except DeploymentUnreachable:
        return None


def has_learned_server() -> bool:
    """Did a self-hosted server ever say what it is to this computer? False on every hosted-only one."""
    return any(_read_document(server, entry.get("document") if isinstance(entry, dict) else None).is_self_hosted
               for server, entry in _load_servers().items())


def is_learned_mcp_url(url: object) -> bool:
    """Is `url` the MCP one of the saved servers named (or stands for one that has none, `mcp_token.get_bearer_mcp_url`)?"""
    if not isinstance(url, str) or is_our_address(url):
        return False
    for server, entry in _load_servers().items():
        said = _read_document(server, entry.get("document") if isinstance(entry, dict) else None)
        if said.is_self_hosted and url in (said.mcp_url, server + "/mcp"):
            return True
    return False


def get_support_contact(server: str | None = None) -> str:
    """Who a person on `server` (default: the one this computer is set to) writes to. No request, never raises."""
    try:
        if server is None:
            from ..settings import resolve

            server = resolve().base_url
        said = load_deployment(server)
    except Exception:  # noqa: BLE001 -- it is a line in an error already being said
        said = None
    return (said.support_contact or OWN_SUPPORT_CONTACT) if said is not None and said.is_self_hosted else SUPPORT_CONTACT


def get_docs_prefix(server: str) -> str:
    """What the link in a message from `server` must start with: our docs, or its own for a self-hosted one ("" = it
    has none, so no link). No request, never raises: it is read while an error is being said."""
    try:
        said = load_deployment(server)
    except Exception:  # noqa: BLE001 -- the error itself matters more than its link
        said = None
    if said is None or not said.is_self_hosted:
        return DOCS_URL_PREFIX
    return f"{said.docs_url}/" if said.docs_url else ""


def _get_server_key(server: str) -> str:
    """One spelling per server (`core/deployment.ts` `getServerKey` restates it)."""
    from ..settings import normalize_endpoint

    return normalize_endpoint(server)


def _get_path() -> Path:
    from ..device_identity import device_file

    return device_file().parent / FILENAME


#: The file as last read: (path, its version, its servers). A list of links asks once a row. The version is mtime and inode:
#: two saves within one clock tick (4 ms) share a mtime, and each save makes a new file.
_read_last: tuple[Path, tuple[int, int], dict] | None = None


def _load_servers() -> dict:
    global _read_last
    path = _get_path()
    try:
        info = path.stat()
        version = (info.st_mtime_ns, info.st_ino)
        if _read_last is not None and _read_last[:2] == (path, version):
            return _read_last[2]
        servers = _read_servers(path)
    except (OSError, ValueError, RecursionError):
        return {}
    _read_last = (path, version, servers)
    return servers


def _read_servers(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    servers = data.get("servers") if isinstance(data, dict) else None
    return servers if isinstance(servers, dict) else {}


def _save_document(server: str, document: Mapping) -> None:
    """Best effort: a folder that cannot be written costs one request a command."""
    from probe.foundation.version_policy.version_policy import atomic_write_json

    servers = {**_load_servers(), _get_server_key(server): {"fetched_at": time.time(), "document": dict(document)}}

    def get_age(item: tuple[str, object]) -> float:
        asked_at = item[1].get("fetched_at") if isinstance(item[1], dict) else None
        return float(asked_at) if isinstance(asked_at, (int, float)) else 0.0

    kept = dict(sorted(servers.items(), key=get_age)[-_MAX_SERVERS:])
    atomic_write_json(_get_path(), {"v": 1, "servers": kept})


def _fetch_document(server: str) -> dict:
    """The server's own answer. {} where it has no such route (an older one): nothing optional is there."""
    from probe.foundation.credential_http.credential_http import open_request
    from probe.foundation.tls.tls import ssl_context

    url = server.rstrip("/") + DEPLOYMENT
    if not url.startswith(("https://", "http://")):
        raise ValueError("not an http(s) address")
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with open_request(request, timeout=TIMEOUT_S, context=ssl_context()) as answer:
            data = json.loads(answer.read(_MAX_BYTES).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code == 404:
            return {}
        raise OSError(f"it answered {exc.code}") from exc
    if not isinstance(data, dict) or data.get("operator") not in (_HOSTED_OPERATOR, SELF_HOSTED_OPERATOR):
        raise ValueError("its answer is not a Probe server's")
    return data


def _read_document(server: str, document: object) -> Deployment:
    """The addresses in `document`, without any it may not give: one of ours is never a self-hosted server's."""
    document = document if isinstance(document, Mapping) else {}
    addresses = document.get("addresses")
    addresses = addresses if isinstance(addresses, Mapping) else {}
    is_plain_server = server.lower().startswith("http://")

    def read(name: str) -> str | None:
        value = addresses.get(name)
        if not isinstance(value, str) or is_our_address(value):
            return None
        value = value.strip().rstrip("/")
        # A key goes to the MCP: never in the clear, unless the person's own server is.
        is_safe = value.startswith("https://") or (is_plain_server and value.startswith("http://"))
        return value if is_safe and not any(char.isspace() or char in '"\\' for char in value) else None

    return Deployment(server=server.rstrip("/"), is_self_hosted=document.get("operator") == SELF_HOSTED_OPERATOR,
                      mcp_url=read("mcp"), dashboard_url=read("dashboard"), support_contact=_read_support(document),
                      docs_url=_read_docs(document), **_read_clients(document))


def _read_clients(document: Mapping) -> dict:
    """`clients`: the index and the plugins, each only when it is an address and nothing a shell or git would run."""
    clients = document.get("clients")
    clients = clients if isinstance(clients, Mapping) else {}
    index, plugins = clients.get("python_index"), clients.get("plugins")
    plugins = plugins if isinstance(plugins, Mapping) else {}
    url, ref = plugins.get("url"), plugins.get("ref")
    is_source = isinstance(url, str) and _PLUGIN_URL.fullmatch(url) and (
        ref is None or (isinstance(ref, str) and _PLUGIN_REF.fullmatch(ref)))
    return {"python_index": index if isinstance(index, str) and _INDEX_URL.fullmatch(index) else None,
            "plugins": PluginSource(url, ref) if is_source else None}


def _read_docs(document: Mapping) -> str | None:
    """`links.docs`, no trailing slash. A link and no key's address, so it may be ours."""
    links = document.get("links")
    value = links.get("docs") if isinstance(links, Mapping) else None
    is_link = isinstance(value, str) and value.startswith("https://") and value.isprintable() and " " not in value
    return value.rstrip("/") if is_link else None


def _read_support(document: Mapping) -> str | None:
    """`links.support` as a person reads it: a `mailto:` is its address."""
    links = document.get("links")
    value = links.get("support") if isinstance(links, Mapping) else None
    if not isinstance(value, str) or not value.isprintable():
        return None
    return value.removeprefix("mailto:").partition("?")[0].strip() or None


def _get_reason(exc: Exception) -> str:
    return str(getattr(exc, "reason", None) or exc) or type(exc).__name__
