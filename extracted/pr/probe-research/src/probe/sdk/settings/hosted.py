"""Probe's hosted service under each of its names: one API and one MCP, several hosts.

Compare endpoints by service here; send to the configured address (`normalize_endpoint` stays spelling only).
"""

from __future__ import annotations

import unicodedata
from urllib.parse import urlsplit, urlunsplit

from .settings import normalize_endpoint

#: Every address of the hosted API, the new name first (phase B makes it the default).
HOSTED_API_URLS = ("https://api.prbe.ai", "https://api.research.prbe.ai", "https://api.platform.prbe.ai")
#: Every address of the hosted MCP, the new name first.
HOSTED_MCP_URLS = ("https://mcp.prbe.ai/mcp", "https://mcp.research.prbe.ai/mcp")
#: Every hosted API name as a local state key hashes it: the name those keys were made under, so none changes
#: when the default moves to the new name (a login or a bare `PROBE_TOKEN` with no saved address follows it).
KEY_ORIGIN = "https://api.research.prbe.ai"
#: Who to write to about our own service.
SUPPORT_CONTACT = "support@prbe.ai"


def _get_https_host(url: object, path: str = "") -> str:
    """`url`'s host when it is exactly an https root at `path` after spelling cleanup (case, `:443`, a trailing
    slash), else "": no other port, path, query, fragment, user:password part or trailing dot, never a non-str.
    Strict like the launcher's and the hooks' copies: a key is sent only where all of them agree."""
    if not isinstance(url, str):
        return ""
    try:
        parts = urlsplit(normalize_endpoint(url))
        port = parts.port
    except ValueError:
        return ""
    if parts.scheme != "https" or "@" in parts.netloc or port is not None:
        return ""
    if parts.path != path or parts.query or parts.fragment:
        return ""
    return parts.hostname or ""


def remove_url_login(url: str) -> str | None:
    """`url` as a job elsewhere may be told it: scheme, host, port and path, never a user or password in it, nor a
    query. None for one that is not an http(s) address."""
    try:
        parts = urlsplit(url.strip())
        host, port = parts.hostname, parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    host = f"[{host}]" if ":" in host else host
    netloc = host if port is None else f"{host}:{port}"
    return urlunsplit((parts.scheme, netloc, parts.path.rstrip("/"), "", ""))


#: The dots IDNA reads as "." (UTS #46): httpx sends `platform。prbe。ai` to `platform.prbe.ai`.
_UNICODE_DOTS = str.maketrans({"\u3002": ".", "\uff0e": ".", "\uff61": "."})


def _get_any_host(url: object) -> str:
    """`url`'s host whatever its scheme, port, path or user:password part, as the sender resolves it: compatibility
    forms folded (NFKC: fullwidth letters), Unicode dots as ".", lower case, no trailing dot. Lenient on purpose: it
    only ever refuses, so a spelling that dodges it must not read as self-hosted and get a key."""
    if not isinstance(url, str):
        return ""
    try:
        host = urlsplit(url.strip()).hostname or ""
    except ValueError:
        return ""
    return unicodedata.normalize("NFKC", host).translate(_UNICODE_DOTS).lower().rstrip(".")


#: Probe's own hosts that are not its API, by what they are (C3), at any path: the dashboard's `/api` proxy drops the
#: key (a 401 there would read as a refused login), and the others serve no API at all.
NON_API_SITES = {
    "platform.prbe.ai": "Probe's dashboard",
    "research.prbe.ai": "Probe's old dashboard address",
    "prbe.ai": "Probe's website",
    "www.prbe.ai": "Probe's website",
    "useprobe.ai": "Probe's website",
    "www.useprobe.ai": "Probe's website",
    "docs.prbe.ai": "Probe's docs",
}


def get_non_api_name(url: object) -> str | None:
    """What `url` is when it names one of Probe's hosts that is not its API ("Probe's dashboard"), else None."""
    if is_hosted_mcp_host(url):
        return "Probe's MCP server"
    if not isinstance(url, str):
        return None
    return NON_API_SITES.get(_get_any_host(url).lower())


_HOSTED_API_HOSTS = frozenset(_get_https_host(url) for url in HOSTED_API_URLS)
_HOSTED_MCP_HOSTS = frozenset(_get_https_host(url, "/mcp") for url in HOSTED_MCP_URLS)


def is_hosted_api(url: object) -> bool:
    """Is `url` the hosted Probe API under any of its names: the bare https root, nothing after it?"""
    return _get_https_host(url) in _HOSTED_API_HOSTS


def is_hosted_mcp(url: object) -> bool:
    """Is `url` the hosted Probe MCP under any of its names (https, at `/mcp`)?"""
    return _get_https_host(url, "/mcp") in _HOSTED_MCP_HOSTS


def is_hosted_api_host(url: object) -> bool:
    """Is `url`'s host a hosted API name, any scheme, port or path? For refusing a pairing, never for sending a key."""
    return _get_any_host(url) in _HOSTED_API_HOSTS


def is_hosted_mcp_host(url: object) -> bool:
    """Is `url`'s host a hosted MCP name, any scheme, port or path? For refusing a pairing, never for sending a key."""
    return _get_any_host(url) in _HOSTED_MCP_HOSTS


def is_same_deployment(mcp_url: object, api_url: object) -> bool:
    """May a key the API at `api_url` minted go to the MCP at `mcp_url`? When either half's host is a hosted name,
    only when both are the strict hosted endpoints; two self-hosted halves pass (no deployment identity is recorded)."""
    if is_hosted_mcp_host(mcp_url) or is_hosted_api_host(api_url):
        return is_hosted_mcp(mcp_url) and is_hosted_api(api_url)
    return True


def get_hosted_mcp_url(api_url: object) -> str | None:
    """The hosted MCP beside a hosted API name, None beside any other. The new names pair (the first of each list);
    every older API name keeps the older MCP name, so an install set up before the new names, and an egress rule
    that names only the old hosts, reads where it always did."""
    if not is_hosted_api(api_url):
        return None
    is_new_name = _get_https_host(api_url) == _get_https_host(HOSTED_API_URLS[0])
    return HOSTED_MCP_URLS[0] if is_new_name else HOSTED_MCP_URLS[1]


def get_key_origin(url: object) -> str:
    """`url` as a local state key hashes it: any hosted API name as `KEY_ORIGIN`, anything else unchanged. Never
    a destination."""
    if is_hosted_api(url):
        return KEY_ORIGIN
    return url if isinstance(url, str) else ""


def is_same_service(first: object, second: object) -> bool:
    """Do two API endpoints name one service: equal after spelling cleanup, or both the hosted API?
    A key stored for one hosted name is good at every hosted name; never across hosted and self-hosted.
    False for anything that is not a str (a stamp read from JSON can hold a number)."""
    if not isinstance(first, str) or not isinstance(second, str):
        return False
    first_url, second_url = normalize_endpoint(first), normalize_endpoint(second)
    if first_url and first_url == second_url:
        return True
    return is_hosted_api(first_url) and is_hosted_api(second_url)
