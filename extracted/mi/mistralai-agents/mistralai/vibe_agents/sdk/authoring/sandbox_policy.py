"""Network and credential policy shared by every sandbox type.

Each sandbox type translates this policy to its own mechanism, and refuses at construction a
part it cannot enforce: a sandbox never runs with a weaker policy than the one its author wrote.
"""

from collections.abc import Sequence
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from mistralai.vibe_agents.session_workflow import settings_rules
from mistralai.vibe_agents.session_workflow.agent_settings import Network
from mistralai.vibe_agents.session_workflow.settings_rules import NetworkMode

from ..sandbox.proxy_lifecycle import SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS
from .secrets import SecretOrigin, validate_secret_name

NETWORK_MODES: tuple[NetworkMode, ...] = ("none", "all", "allow")


class HeaderBinding(BaseModel):
    """Add a secret to the HTTPS requests that a sandbox sends to one host.

    ``secret_name`` picks a secret that ``Agent(secrets=...)`` declares. A sandbox that lists
    ``HeaderBinding`` in ``supported_header_bindings`` takes it, and adds ``prefix + value + suffix`` as
    the ``header`` of each matching request. A ``MistralSandbox`` takes it too, for a secret declared
    as ``MistralSecret.workspace(NAME)``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["header_binding"] = "header_binding"
    """Always ``"header_binding"``."""
    host: str
    """The ``host`` or ``host:port`` whose requests get the header."""
    header: str
    """The name of the header, such as ``"Authorization"``."""
    secret_name: str
    """The name of a secret that ``Agent(secrets=...)`` declares."""
    path_prefix: str = "/"
    """Only requests whose path starts with it get the header."""
    prefix: str = ""
    """The text before the secret's value, such as ``"Bearer "``."""
    suffix: str = ""
    """The text after the secret's value."""

    @field_validator("host")
    @classmethod
    def _validate_host(cls, host: str) -> str:
        return settings_rules.normalize_host(host)

    @field_validator("header")
    @classmethod
    def _validate_header(cls, header: str) -> str:
        return settings_rules.check_secret_header(header)

    @field_validator("prefix", "suffix")
    @classmethod
    def _validate_affix(cls, affix: str) -> str:
        return settings_rules.check_header_affix(affix)

    @field_validator("secret_name")
    @classmethod
    def _validate_secret_name(cls, secret_name: str) -> str:
        return validate_secret_name(secret_name)

    @field_validator("path_prefix")
    @classmethod
    def _validate_path_prefix(cls, path_prefix: str) -> str:
        return settings_rules.check_path_prefix(path_prefix)


# git reaches github.com, and gh reaches the GitHub API.
_GITHUB_HOSTS = ("github.com", "api.github.com")


class GitHubBinding(BaseModel):
    """Give a sandbox Git and GitHub API access as the session user.

    Sandbox Proxy gets a short-lived token for the user's GitHub access, and the sandbox's ``git``
    and ``gh`` use it without seeing it. It does more than a header binding: it also sets up ``git``
    and ``gh``, and checks each request against ``repos``. It takes no ``secret_name`` because the
    token never comes from ``Agent(secrets=...)``. ``repos`` lists the ``owner/repository`` names the
    sandbox can reach, or is ``"all"`` for every repository the user can reach. The token is renewed
    before ``ttl_seconds`` elapse.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["github"] = "github"
    """Always ``"github"``."""
    repos: tuple[str, ...] | Literal["all"]
    """The ``owner/repository`` names the sandbox can reach, or ``"all"`` for every repository the user
    can reach."""
    ttl_seconds: int = Field(default=3600, gt=SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS)
    """How long one token lives; it is renewed before it expires."""
    host: str = "github.com"
    """The GitHub host: ``"github.com"``."""

    @field_validator("repos", mode="before")
    @classmethod
    def _validate_repos(cls, repos: object) -> object:
        if isinstance(repos, str) and repos != "all":
            raise ValueError(f'repos takes a sequence of repositories or "all": write repos=({repos!r},)')
        if isinstance(repos, Sequence) and not isinstance(repos, str) and not repos:
            raise ValueError('repos needs at least one repository; pass repos="all" for every repository')
        return repos

    @field_validator("host")
    @classmethod
    def _validate_host(cls, host: str) -> str:
        if host.strip() != "github.com":
            raise ValueError(f"GitHubBinding supports only github.com, not {host!r}")
        return "github.com"


class MistralApiBinding(BaseModel):
    """Give a sandbox Mistral API access as the session user.

    Sandbox Proxy gives the sandbox a ``MISTRAL_API_KEY`` that only the proxy accepts, and the
    proxy URL as ``MISTRAL_API_HTTP_PROXY``. Clients that send their Mistral API requests through
    that proxy, such as the ``agents`` CLI, act as the session user without seeing a real
    credential. The credential is renewed before ``ttl_seconds`` elapse.

    ``run_as`` names that identity. ``"auto"``, the only value, is the session's user, or, in a
    local run, the user of ``MISTRAL_API_KEY``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["mistral_api"] = "mistral_api"
    """Always ``"mistral_api"``."""
    run_as: Literal["auto"] = "auto"
    """``"auto"``, the only value: the session's user, or, in a local run, the user of
    ``MISTRAL_API_KEY``."""
    ttl_seconds: int = Field(default=3600, gt=SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS)
    """How long one credential lives; it is renewed before it expires."""

    @field_validator("run_as", mode="before")
    @classmethod
    def _validate_run_as(cls, run_as: object) -> object:
        if run_as == "deployment":
            raise ValueError(
                'MistralApiBinding(run_as="deployment") is not supported: Sandbox Proxy gives a service '
                'account no Mistral API access yet. Use run_as="auto", the session user.'
            )
        return run_as


class WorkspaceHeaderBindings(BaseModel):
    """Route a Mistral sandbox through Sandbox Proxy, and apply the rules a workspace admin stored there.

    Each rule adds a workspace secret to the HTTPS requests that match it. The rules and their
    secrets are not in the agent code, and the sandbox never sees the secrets.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["workspace_header_bindings"] = "workspace_header_bindings"
    """Always ``"workspace_header_bindings"``."""


type SandboxHeaderBinding = Annotated[
    HeaderBinding | GitHubBinding | MistralApiBinding | WorkspaceHeaderBindings,
    Field(discriminator="kind"),
]


def network_blocks(network: Network, binding: SandboxHeaderBinding) -> str | None:
    """Say what ``binding`` needs that ``network`` blocks, or return None when the network reaches it."""

    if isinstance(binding, WorkspaceHeaderBindings):
        return None if network.mode != "none" else "applies rules to outbound connections"
    if isinstance(binding, MistralApiBinding):
        # The API host depends on the deployment, so only a closed network is known to block it.
        return None if network.mode != "none" else "needs network access to the Mistral API"
    hosts = _GITHUB_HOSTS if isinstance(binding, GitHubBinding) else (binding.host,)
    blocked = [host for host in hosts if not network.reaches(host)]
    return f"needs network access to {', '.join(blocked)}" if blocked else None


class SandboxPolicy(BaseModel):
    """The network and header binding of one sandbox, as they travel with its serialized state."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    network: Network = Network()
    header_bindings: tuple[SandboxHeaderBinding, ...] = ()
    # The origin of each secret that header_bindings names, bound by the Harness that holds the sandbox.
    secret_origins: dict[str, SecretOrigin] = Field(default_factory=dict)


__all__ = [
    "NETWORK_MODES",
    "GitHubBinding",
    "Network",
    "NetworkMode",
    "SandboxHeaderBinding",
    "SandboxPolicy",
    "HeaderBinding",
    "MistralApiBinding",
    "WorkspaceHeaderBindings",
    "network_blocks",
]
