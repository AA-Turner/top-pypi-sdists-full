"""Validation for declared HTTP API destinations; no credentials are resolved here."""

import ipaddress
import re
from urllib.parse import unquote, urlsplit


def validate_http_apis(apis: dict[str, str]) -> dict[str, str]:
    if len(apis) > 16:
        raise ValueError("A connection may declare at most 16 HTTP APIs")
    for name in apis:
        if re.fullmatch(r"[a-z][a-z0-9_]{0,63}", name) is None:
            raise ValueError("HTTP API names must be lowercase identifiers")
    return {name: validate_http_api_url(url) for name, url in apis.items()}


def validate_http_api_url(url: str) -> str:
    """One API base URL the proxy may call, normalized to end with a slash."""
    parts = urlsplit(url)
    if (
        len(url) > 2048
        or parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.port not in (None, 443)
        or parts.query
        or parts.fragment
        or has_unsafe_path(url)
    ):
        raise ValueError(
            "HTTP API base URLs must be absolute HTTPS URLs without credentials or queries"
        )
    problem = host_problem(parts.hostname)
    if problem == "invalid":
        raise ValueError("HTTP API host is invalid")
    if problem == "not_public":
        raise ValueError("HTTP API base URLs must address public hosts")
    return url.rstrip("/") + "/"


def host_problem(hostname: str) -> str | None:
    """Why SegmentStream would refuse to send requests to `hostname`, or None."""
    host = hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        return "not_public"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if re.fullmatch(r"[a-z0-9.-]+", host) is None or "." not in host:
            return "invalid"
        return None
    if not address.is_global or address.is_multicast:
        return "not_public"
    return None


def has_unsafe_path(url: str) -> bool:
    """True for URLs the backend refuses: non-ASCII, backslashes or dot segments."""
    return (
        "\\" in url
        or any(ord(char) < 33 or ord(char) > 126 for char in url)
        or any(segment in (".", "..") for segment in unquote(urlsplit(url).path).split("/"))
    )
