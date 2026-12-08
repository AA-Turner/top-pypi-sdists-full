"""Shared validation and URL construction for sandbox-scoped requests."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

from azure.containerapps.sandbox._generated.operations._operations import build_sandboxes_get_request

_CONTROL_CHARACTERS = re.compile(r"[\x00-\x20\x7f]")
_DNS_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")
_STREAM_PATHS = frozenset({"exec/stream", "logstream", "portforward/stream", "processes/stream"})


def _sandbox_url(
    endpoint: str,
    subscription_id: str,
    resource_group: str,
    sandbox_group: str,
    sandbox_id: str,
    api_version: str,
    operation: str,
    container_name: str | None,
) -> str:
    """Build a stream URL from the generated sandbox path without unsafe segments."""
    if not isinstance(endpoint, str) or _CONTROL_CHARACTERS.search(endpoint) or "\\" in endpoint:
        raise ValueError("endpoint must be a valid HTTPS management endpoint.")
    try:
        parsed = urlsplit(endpoint)
        hostname = parsed.hostname
        endpoint_port = parsed.port
    except ValueError as exc:
        raise ValueError("endpoint must be a valid HTTPS management endpoint.") from exc
    if (
        parsed.scheme != "https"
        or not hostname
        or hostname.rstrip(".") == "management.azure.com"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or "?" in endpoint
        or "#" in endpoint
        or (endpoint_port is not None and not 1 <= endpoint_port <= 65535)
        or parsed.netloc.endswith(":")
    ):
        raise ValueError(
            "endpoint must be an HTTPS data-plane origin (not management.azure.com) "
            "without credentials, path, query, or fragment."
        )
    if ":" in hostname:
        if not re.fullmatch(r"\[[0-9A-Fa-f:.]+\](?::[0-9]+)?", parsed.netloc):
            raise ValueError("endpoint contains an invalid host.")
        try:
            ipaddress.IPv6Address(hostname)
        except ValueError as exc:
            raise ValueError("endpoint contains an invalid host.") from exc
    elif len(hostname) > 253 or any(
        not _DNS_LABEL.fullmatch(label) for label in hostname.rstrip(".").split(".")
    ):
        raise ValueError("endpoint contains an invalid host.")

    if not isinstance(api_version, str) or not api_version:
        raise ValueError("api_version must be a nonempty string.")
    if operation not in _STREAM_PATHS:
        raise ValueError("Unsupported sandbox stream operation.")
    if container_name is not None and not isinstance(container_name, str):
        raise ValueError("container_name must be a string or None.")

    request = build_sandboxes_get_request(
        sandbox_id,
        subscription_id,
        resource_group,
        sandbox_group,
        api_version=api_version,
    )
    request_url = urlsplit(request.url)
    path = f"{request_url.path.rstrip('/')}/{operation}"
    query = parse_qsl(request_url.query, keep_blank_values=True)
    if container_name is not None:
        query.append(("containerName", container_name))
    return urlunsplit(("https", parsed.netloc, path, urlencode(query, quote_via=quote), ""))
