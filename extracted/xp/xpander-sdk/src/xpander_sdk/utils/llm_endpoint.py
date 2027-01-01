"""Where a user-chosen model endpoint may be dialled from inside xpander.

An endpoint a user names (an agent's `llm_api_base`, an org custom provider, an AWS endpoint override)
is called from our own pods, which can reach the cloud metadata service and the cluster. Anywhere, such
an endpoint is never link-local or a metadata address. In xpander cloud it is also never loopback,
private, carrier-grade NAT or a cluster-internal name: those belong to xpander. A self-hosted install
keeps private and loopback hosts, where its own vLLM or gateway usually lives.

The rule runs when the URL is saved and again when it is called: the host is resolved and every address
must pass. A name that does not resolve passes, because a call to it cannot connect anywhere.

A mirror of xpander-mono `xpander_dev_utils/net/llm_endpoint.py` (the SDK cannot import it):
the same rules, formatted to this repo's Black; change both together.
"""

import asyncio
import ipaddress
import os
import socket
import time
from typing import Dict, Optional, Tuple
from urllib.parse import urlsplit

_CGNAT = ipaddress.ip_network("100.64.0.0/10")
# AWS's IPv6 metadata address sits in unique-local space, which a self-hosted install otherwise keeps
_METADATA_V6 = ipaddress.ip_address("fd00:ec2::254")
_METADATA_NAMES = frozenset(
    {
        "metadata",
        "metadata.google.internal",
        "instance-data",
        "instance-data.ec2.internal",
        "metadata.azure.com",
    }
)
# in xpander cloud these names reach the pod itself whatever DNS says; every other cluster name resolves to a private address
_CLOUD_BLOCKED_NAMES = frozenset({"localhost"})
_CLOUD_BLOCKED_SUFFIXES = (".localhost",)

RESOLVE_CACHE_SECONDS = 30.0
_CACHE_MAX = 4096
_cache: Dict[Tuple[str, int, bool], Tuple[float, Optional[str]]] = {}

REFUSED = "an endpoint at a private, cluster or metadata address"


def is_xpander_cloud() -> bool:
    """True only when IS_XPANDER_CLOUD is exactly "true": this install is xpander cloud, so the stricter rule applies."""
    return os.getenv("IS_XPANDER_CLOUD", "false") == "true"


def _literal(host: str) -> Optional[ipaddress._BaseAddress]:
    """The address a host spells, including the shorthand IPv4 forms resolvers accept (2852039166, 0xa9fea9fe, 169.254.43518)."""
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass
    try:
        return ipaddress.ip_address(socket.inet_aton(host))
    except (OSError, ValueError):
        return None


def address_refused(ip: ipaddress._BaseAddress, *, cloud: bool) -> bool:
    """Never link-local, metadata, multicast, unspecified or reserved; in cloud also never loopback, private or CGNAT."""
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    if ip.is_loopback:
        # ::1 also reads as reserved; loopback is the pod itself, which only a self-hosted install may name
        return cloud
    if (
        ip == _METADATA_V6
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_reserved
    ):
        return True
    return cloud and (ip.is_loopback or ip.is_private or ip in _CGNAT)


def _target(url: object) -> Optional[Tuple[str, int]]:
    """(host, port) of an http(s) URL; None for anything that is not one."""
    if not isinstance(url, str) or not url.strip():
        return None
    try:
        parts = urlsplit(url.strip())
        host = (parts.hostname or "").rstrip(".").lower()
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not host:
        return None
    return host, port


def _name_refused(host: str, cloud: bool) -> bool:
    if host in _METADATA_NAMES:
        return True
    return cloud and (
        host in _CLOUD_BLOCKED_NAMES or host.endswith(_CLOUD_BLOCKED_SUFFIXES)
    )


def _resolve(host: str, port: int) -> list:
    return [
        info[4][0] for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    ]


def llm_endpoint_refusal(
    url: object, *, cloud: Optional[bool] = None, resolve: bool = True
) -> Optional[str]:
    """None when the endpoint may be called, else a short reason (never the URL itself). Resolving blocks; async callers use `allm_endpoint_refusal`, and `resolve=False` answers names from its cache only."""
    if url is None or (isinstance(url, str) and not url.strip()):
        return None
    cloud = is_xpander_cloud() if cloud is None else cloud
    target = _target(url)
    if target is None:
        return "an endpoint that is not an http(s) URL"
    host, port = target
    if _name_refused(host, cloud):
        return REFUSED
    literal = _literal(host.strip("[]"))
    if literal is not None:
        return REFUSED if address_refused(literal, cloud=cloud) else None
    key = (host, port, cloud)
    cached = _cache.get(key)
    if cached is not None and cached[0] > time.monotonic():
        return cached[1]
    if not resolve:
        # a caller that cannot block answers from what an async caller already resolved
        return None
    try:
        addresses = _resolve(host, port)
    except (OSError, UnicodeError):
        # nothing to connect to: the call itself fails, so there is nothing to refuse
        return None
    refused = any(
        address_refused(ipaddress.ip_address(a.split("%", 1)[0]), cloud=cloud)
        for a in addresses
    )
    verdict = REFUSED if refused else None
    if len(_cache) >= _CACHE_MAX:
        _cache.clear()
    _cache[key] = (time.monotonic() + RESOLVE_CACHE_SECONDS, verdict)
    return verdict


async def allm_endpoint_refusal(
    url: object, *, cloud: Optional[bool] = None
) -> Optional[str]:
    """llm_endpoint_refusal off the event loop, answered from the cache without a thread hop when it can be."""
    target = _target(url)
    if target is not None:
        cached = _cache.get(
            (target[0], target[1], is_xpander_cloud() if cloud is None else cloud)
        )
        if cached is not None and cached[0] > time.monotonic():
            return cached[1]
        if _literal(target[0].strip("[]")) is not None or _name_refused(
            target[0], is_xpander_cloud() if cloud is None else cloud
        ):
            return llm_endpoint_refusal(url, cloud=cloud, resolve=False)
    return await asyncio.to_thread(llm_endpoint_refusal, url, cloud=cloud)


def clear_cache() -> None:
    """Forget every cached address verdict."""
    _cache.clear()


__all__ = [
    "REFUSED",
    "address_refused",
    "allm_endpoint_refusal",
    "clear_cache",
    "is_xpander_cloud",
    "llm_endpoint_refusal",
]
