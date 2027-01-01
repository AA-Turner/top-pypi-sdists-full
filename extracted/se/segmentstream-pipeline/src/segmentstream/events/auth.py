"""Authentication declarations for managed event streams."""

import ipaddress
import re
from typing import Literal
from urllib.parse import urlsplit

import idna
from pydantic import BaseModel, ConfigDict, field_validator


def normalize_origin(value: str) -> str:
    """Normalize an exact browser origin or a complete leftmost wildcard label."""
    if not value or len(value.encode("utf-8")) > 255 or any(c.isspace() for c in value):
        raise ValueError("origin must contain at most 255 UTF-8 bytes and no whitespace")
    match = re.fullmatch(r"(https?)://([^/?#]+)", value, re.IGNORECASE)
    if match is None or "@" in match[2] or "\\" in value or "%" in value:
        raise ValueError("origin must be scheme://host[:port], without URL components")
    parts = urlsplit(value)
    host = parts.hostname
    if host is None or host.endswith(".") or parts.port == 0 or match[2].endswith(":"):
        raise ValueError("invalid origin host or port")
    wildcard = host.startswith("*.")
    host = host[2:] if wildcard else host
    if "*" in host:
        raise ValueError("wildcards must occupy the complete leftmost DNS label")
    host, authority, address = _normalize_host(host, wildcard)
    if parts.scheme.lower() == "http" and (
        wildcard or not (host == "localhost" or address is not None and address.is_loopback)
    ):
        raise ValueError("HTTP origins are restricted to explicit localhost or loopback")
    port = parts.port
    if port is not None and port != (443 if parts.scheme.lower() == "https" else 80):
        authority += f":{port}"
    normalized = f"{parts.scheme.lower()}://{'*.' if wildcard else ''}{authority}"
    if len(normalized.encode("utf-8")) > 255:
        raise ValueError("normalized origin exceeds 255 UTF-8 bytes")
    return normalized


def _normalize_host(
    host: str, wildcard: bool
) -> tuple[str, str, ipaddress.IPv4Address | ipaddress.IPv6Address | None]:
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        if wildcard:
            raise ValueError("wildcard IP addresses are unsupported")
        host = address.compressed
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
            mapped = int(address.ipv4_mapped)
            host = f"::ffff:{mapped >> 16:x}:{mapped & 0xFFFF:x}"
        authority = f"[{host}]" if address.version == 6 else host
    else:
        host = idna.encode(host, uts46=True, std3_rules=True).decode("ascii").lower()
        if (
            host.endswith(".")
            or wildcard
            and host == "localhost"
            or re.fullmatch(r"(?:0x[0-9a-f]+|[0-9]+)(?:\.(?:0x[0-9a-f]+|[0-9]+))*", host)
        ):
            raise ValueError("invalid origin host")
        authority = host
    return host, authority, address


class WriteKey(BaseModel):
    """Require a managed write key in the sender's bearer authorization header."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    type: Literal["write_key"] = "write_key"


class Origin(BaseModel):
    """Admit browser requests from declared exact origins or HTTPS subdomains."""

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    type: Literal["origin"] = "origin"
    origins: tuple[str, ...]

    def __init__(self, origins: tuple[str, ...], **data: object) -> None:
        super().__init__(origins=origins, **data)

    @field_validator("origins")
    @classmethod
    def validate_origins(cls, origins: tuple[str, ...]) -> tuple[str, ...]:
        if not 1 <= len(origins) <= 100:
            raise ValueError("a stream requires between 1 and 100 origin patterns")
        return tuple(sorted({normalize_origin(value) for value in origins}))


class WorkspaceOrigin(BaseModel):
    """Admit browser events from this workspace's serving production app origin."""

    model_config = ConfigDict(frozen=True, extra="forbid")
    type: Literal["workspace_origin"] = "workspace_origin"
