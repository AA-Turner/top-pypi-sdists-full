"""DeploymentDocument: who runs a Probe server, its public addresses, its links and what is switched on.

Public (no sign-in), so it never holds a version, a bucket, a key, a team or a customer name. An address is what the
operator set, so an install used only from inside its cluster names its Service there; no other internal host is in it.
None = the feature is hidden; a reader never puts one of Probe's hosted addresses in its place.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from ..compat import StrEnum

#: Raised only when a field changes meaning or goes. New fields do not raise it: a reader ignores unknown ones.
SCHEMA_VERSION = 1
#: One example document per operator (`hosted.json`, `self_hosted.json`), for readers in other languages.
EXAMPLES_FOLDER = Path(__file__).parent / "examples"


class Operator(StrEnum):
    """Who runs a server: us, or a customer."""

    HOSTED = "hosted"
    SELF_HOSTED = "self_hosted"


class _Part(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")


class DeploymentAddresses(_Part):
    """Where people and agents reach this server, no trailing slash."""

    api: str
    dashboard: str
    # The MCP endpoint an agent connects to, its path included (`https://mcp.example.com/mcp`).
    mcp: str | None = None


class DeploymentLinks(_Part):
    """`https://` links; `support` may also be `mailto:`."""

    docs: str | None = None
    support: str | None = None
    status: str | None = None
    terms: str | None = None
    privacy: str | None = None


class DeploymentSignIn(_Part):
    """`label` names the identity provider on the sign-in button ("Google")."""

    label: str
    allow_sign_up: bool


class DeploymentSwitches(_Part):
    """What this server does. `telemetry`: clients may send their usage events. `version_check`: it knows the newest
    client versions."""

    billing: bool
    analytics: bool
    telemetry: bool
    version_check: bool
    email: bool


class DeploymentDocument(_Part):
    """The body of `GET /v1/deployment`."""

    schema_version: int = SCHEMA_VERSION
    operator: Operator
    addresses: DeploymentAddresses
    links: DeploymentLinks
    sign_in: DeploymentSignIn
    switches: DeploymentSwitches
