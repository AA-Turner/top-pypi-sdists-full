"""`olyzon-sdk`: every Olyzon API, generated from the OpenAPI documents the
services serve, each call signed with a DPoP-bound Olyzon session.

    import olyzon

    client = olyzon.Client(region="us")  # OLYZON_API_KEY, OLYZON_ORG_ID, …
    me = client.sts.get_caller_identity()

Each service's models are in its module: `olyzon.sts.CallerIdentity`.
"""

from __future__ import annotations

import json
from importlib import metadata, resources
from typing import Any

from ._core.config import (
    ENVIRONMENTS,
    REGIONS,
    ClientSettings,
    Environment,
    M2mTokenSource,
    Region,
)
from ._core.errors import ConfigurationError, ServiceError, StreamCutShortError, StsError
from ._core.session import ForwardedCredentials, GrantReference, Session, UserClient
from ._core.transport import ServerSentEvent
from ._generated import *  # noqa: F403  (the services' modules, BUILD_ENVIRONMENT, SERVICES)
from ._generated import __all__ as _generated
from .client import AsyncClient, Client

try:
    __version__ = metadata.version("olyzon-sdk")
except metadata.PackageNotFoundError:  # pragma: no cover (run from the sources)
    __version__ = "0.0.0"


def manifest() -> dict[str, Any]:
    """What this build was generated from (ADR 0005): its environment, and each
    service's `info.version` and the SHA-256 of its document. The documents
    themselves are next to it, in `olyzon/_generated/specs/`."""
    text = resources.files("olyzon._generated").joinpath("manifest.json").read_text("utf-8")
    result: dict[str, Any] = json.loads(text)
    return result


__all__ = [
    "ENVIRONMENTS",
    "REGIONS",
    "AsyncClient",
    "Client",
    "ClientSettings",
    "ConfigurationError",
    "Environment",
    "ForwardedCredentials",
    "GrantReference",
    "M2mTokenSource",
    "Region",
    "ServerSentEvent",
    "ServiceError",
    "Session",
    "StreamCutShortError",
    "StsError",
    "UserClient",
    "manifest",
    *_generated,
]
