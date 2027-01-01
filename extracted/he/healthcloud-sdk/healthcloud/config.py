from __future__ import annotations

import ipaddress
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import unquote, urlsplit

Environment = Literal["dev", "uat", "prod"]
ServiceName = Literal[
    "patient",
    "vitals",
    "diagnostics",
    "provider",
    "ehr",
    "appointments",
    "rppg",
    "session",
    "telehealth",
    "fieldagent",
    "mcp",
    "connectors",
    "person",
    "graph",
    "analytics",
    "ams",
]

SERVICES: tuple[str, ...] = (
    "patient",
    "vitals",
    "diagnostics",
    "provider",
    "ehr",
    "appointments",
    "rppg",
    "session",
    "telehealth",
    "fieldagent",
    "mcp",
    "connectors",
    "person",
    "graph",
    "analytics",
    "ams",
)


@dataclass
class HCSDKConfig:
    environment: Environment = "dev"
    tenant_id: str | None = None
    access_token: str | None = None
    timeout: float = 30.0
    connectors_gateway_url: str | None = None
    mcp_base_url_override: str | None = None
    ams_base_url_override: str | None = None
    base_url_overrides: Mapping[ServiceName, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        resolve_base_url(self.environment, "patient")
        overrides = normalize_overrides(self.base_url_overrides)
        for service, value in (
            ("connectors", self.connectors_gateway_url),
            ("mcp", self.mcp_base_url_override),
            ("ams", self.ams_base_url_override),
        ):
            if value is not None:
                selected = normalize_base_url(value)
                if service in overrides and overrides[service] != selected:
                    raise ValueError("Conflicting service URL overrides")
                overrides[service] = selected
                setattr(
                    self,
                    {
                        "connectors": "connectors_gateway_url",
                        "mcp": "mcp_base_url_override",
                        "ams": "ams_base_url_override",
                    }[service],
                    selected,
                )
        self.base_url_overrides = overrides


def resolve_base_url(environment: Environment, service: ServiceName) -> str:
    if environment not in ("dev", "uat", "prod"):
        raise ValueError(f'Unsupported HealthCloud environment: "{environment}"')
    if service == "ams":
        if environment == "dev":
            return "https://dev-ams-services.health.cloud/api/ams"
        if environment == "prod":
            return "https://ams-services.health.cloud/api/ams"
        # No AWS UAT AMS host exists yet; UAT keeps its existing hostname.
        return "https://uat-amsservices.health.cloud/api/ams"
    return f"https://{environment}-api-{service}.health.cloud"


def normalize_base_url(value: str) -> str:
    """Validate a service base URL; HTTP is allowed only on literal loopback."""
    error = "Invalid service base URL: expected HTTPS (or literal loopback HTTP); no credentials, query or fragment"
    try:
        if not isinstance(value, str) or not value.isascii() or re.search(r"[\s\\\x00-\x1f\x7f]", value):
            raise ValueError
        parsed = urlsplit(value)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc or any(c in value for c in "?#"):
            raise ValueError
        if "@" in parsed.netloc or "%" in parsed.netloc:
            raise ValueError
        host = parsed.hostname or ""
        if parsed.scheme == "http" and host not in {"127.0.0.1", "::1"}:
            raise ValueError
        if ":" in host:
            if not re.fullmatch(r"\[[0-9a-fA-F:.]+\](?::[0-9]+)?", parsed.netloc):
                raise ValueError
            host = f"[{ipaddress.IPv6Address(host).compressed}]"
        elif re.fullmatch(r"[0-9.]+", host):
            host = str(ipaddress.IPv4Address(host))
        elif (
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?", host)
            or any(
                not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
                for label in host.split(".")
            )
            or host.split(".")[-1].isdigit()
            or re.fullmatch(r"0x[0-9a-f]+", host.split(".")[-1])
        ):
            raise ValueError
        port = parsed.port
        if parsed.netloc.endswith(":") or (port is not None and not 1 <= port <= 65535):
            raise ValueError
        path = parsed.path
        if re.search(r"%(?![0-9a-fA-F]{2})", path) or "//" in path:
            raise ValueError
        decoded = unquote(path)
        if re.search(r"[\\\x00-\x1f\x7f?#%]", decoded) or any(s in {".", ".."} for s in decoded.split("/")):
            raise ValueError
        # Encoded slashes in a configured base path are ambiguous across gateways.
        if re.search(r"%2f", path, re.I):
            raise ValueError
        default_port = 443 if parsed.scheme == "https" else 80
        authority = host if port in (None, default_port) else f"{host}:{port}"
        return f"{parsed.scheme}://{authority}{path.rstrip('/')}"
    except ValueError, TypeError:
        raise ValueError(error) from None


def normalize_overrides(values: Mapping[ServiceName, str] | None) -> dict[ServiceName, str]:
    if values is None:
        return {}
    if not isinstance(values, Mapping) or any(service not in SERVICES for service in values):
        raise ValueError("Invalid service URL overrides: expected known service names")
    return {service: normalize_base_url(value) for service, value in values.items()}


def join_service_url(base: str, path: str) -> str:
    """Append an operation path; never let URL parsing escape the selected base."""
    if not isinstance(path, str) or re.search(r"[\\\x00-\x1f\x7f?#]", path) or "://" in path or path.startswith("//"):
        raise ValueError("Invalid service request path")
    if any(unquote(segment) in {".", ".."} for segment in path.split("/")):
        raise ValueError("Invalid service request path")
    return f"{base.rstrip('/')}/{path.lstrip('/')}"


def with_tenant_id(data: dict, tenant_id: str | None) -> dict:
    if not tenant_id:
        return dict(data)
    out = dict(data)
    out["tenant_id"] = tenant_id
    return out
