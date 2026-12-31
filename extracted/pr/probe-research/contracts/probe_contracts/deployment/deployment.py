"""DeploymentDocument: who runs a Probe server, its public addresses, its links and what is switched on.

Public (no sign-in), so it never holds the server's version, a bucket, a key, a team or a customer name. An address is what the
operator set, so an install used only from inside its cluster names its Service there; no other internal host is in it.
None = the feature is hidden; a reader never puts one of Probe's hosted addresses in its place.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ..compat import StrEnum

#: Raised only when a field changes meaning or goes. New fields do not raise it: a reader ignores unknown ones.
SCHEMA_VERSION = 1
#: One example document per operator (`hosted.json`, `self_hosted.json`), for readers in other languages.
EXAMPLES_FOLDER = Path(__file__).parent / "examples"
#: How every key a self-hosted server mints ends. Clients never send such a key to one of our addresses; the stdlib-only
#: ones restate it (`machine_slot.SELF_HOSTED_TAG`). It starts with "-", which ends the word every secret scrubber matches.
SELF_HOSTED_KEY_TAG = "-selfhosted"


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


#: Goes into a Content-Security-Policy as it is, so nothing that would end or quote a rule there.
_SourceHost = Annotated[str, StringConstraints(pattern=r"^https://[A-Za-z0-9][A-Za-z0-9.:-]*(/[A-Za-z0-9._~/-]*)?$")]


class PageSources(_Part):
    """The `https://` hosts (with a path or not) a pane or overview page may load each kind of file from. An empty
    list = none: those pages use only what is in them."""

    script: list[_SourceHost] = []
    style: list[_SourceHost] = []
    font: list[_SourceHost] = []


#: An address git takes and no other kind (`ext::` runs a command), or an absolute folder.
_PluginUrl = Annotated[
    str, StringConstraints(pattern=r"^((https?|ssh|file)://|git@[A-Za-z0-9][A-Za-z0-9.-]*:|/)[A-Za-z0-9@%:._~/+-]+$")
]
_PluginRef = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._/+-]*$")]


class PluginSource(_Part):
    """Where the coding agents' plugins come from: a git address, or a folder on the person's computer (an absolute
    path). `ref` is a tag, a branch or a commit; None = the address's main branch, or the folder as it is."""

    url: _PluginUrl
    ref: _PluginRef | None = None


class DeploymentClients(_Part):
    """The clients people here run. `command` is what every Probe command starts with, in a shell; `python_index` is
    where the CLI and the SDK are installed from (None = pypi.org)."""

    command: str
    python_index: str | None = None
    plugins: PluginSource


class DeploymentDocument(_Part):
    """The body of `GET /v1/deployment`."""

    schema_version: int = SCHEMA_VERSION
    operator: Operator
    addresses: DeploymentAddresses
    links: DeploymentLinks
    sign_in: DeploymentSignIn
    switches: DeploymentSwitches
    # When the research digest is cut, as a sentence says it ("9am Pacific"). None = an older server.
    digest_time: str | None = None
    # None = the public list every client ships (`probe_contracts.overview_csp`).
    page_sources: PageSources | None = None
    # Only a self-hosted server has it: left out, not null, so the hosted answer is unchanged. Without it a client
    # takes the newest of everything from where it always did.
    clients: DeploymentClients | None = Field(default=None, exclude_if=lambda clients: clients is None)
