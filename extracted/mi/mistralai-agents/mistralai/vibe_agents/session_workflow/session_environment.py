"""The bindings that a Session gives its sandbox in ``agent.environment.header_bindings``.

None adds a secret of the caller:

- ``git_provider``: access to repositories on one Git provider, in a provider-neutral shape, so a new
  provider needs no change here. Sandbox Proxy decides what each provider accepts.
- ``mistral_api``: the JSON of ``agents.MistralApiBinding``.
- ``workspace_header_bindings``: the JSON of ``agents.WorkspaceHeaderBindings``: the secret-injection
  rules a workspace admin stored in Sandbox Proxy.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# Sandbox Proxy renews a credential this long before it expires: sdk/sandbox/proxy_lifecycle.py.
_RENEWAL_MARGIN_SECONDS = 5 * 60


def _printable(value: str) -> str:
    if value != value.strip() or not value.isprintable():
        raise ValueError("must be printable text without surrounding spaces")
    return value


class SessionGitResource(BaseModel):
    """One repository or project on a Git provider."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str = Field(min_length=1, max_length=2048)
    """Its path on the provider, such as ``"acme/api"``."""
    resource_id: str | None = Field(default=None, min_length=1, max_length=256, exclude_if=lambda value: value is None)
    """The provider's ID for it. GitLab needs the project ID; GitHub takes none."""
    branch: str | None = Field(default=None, min_length=1, max_length=1024, exclude_if=lambda value: value is None)
    """The branch the agent's code should start on, such as ``"main"``; ``None`` names none. Neither the SDK nor
    Sandbox Proxy acts on it: the access covers the whole repository, and the agent's tools and hooks read it."""

    @field_validator("path", "resource_id", "branch")
    @classmethod
    def _require_printable(cls, value: str | None) -> str | None:
        return value if value is None else _printable(value)


class SessionGitProviderIntegration(BaseModel):
    """Access to repositories on one Git provider, for the Session's user."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["git_provider"] = "git_provider"
    provider: str = Field(min_length=1, max_length=64, pattern=r"^[a-z][a-z0-9_-]*$")
    """The provider, such as ``"github"`` or ``"gitlab"``."""
    connector_name: str | None = Field(
        default=None, min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_-]+$", exclude_if=lambda value: value is None
    )
    """The connector that holds the user's credential, such as ``"github_app"``. ``None`` for a provider that
    authenticates the Session's user itself, such as ``"git-server"``; Sandbox Proxy refuses it for the others."""
    host: str = Field(min_length=1, max_length=259, pattern=r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*(:[1-9][0-9]{0,4})?$")
    """The provider's host, with its port if it has one, such as ``"github.com"``. Read in lower case, without
    the default ``:443``."""
    resources: tuple[SessionGitResource, ...] | Literal["all"]
    """The repositories the sandbox reaches, or ``"all"``: every repository the connection reaches. Required,
    so a Session never reaches every repository unless its creator says so."""
    ttl_seconds: int | None = Field(default=None, gt=_RENEWAL_MARGIN_SECONDS, exclude_if=lambda value: value is None)
    """How long one token lives; it is renewed before it expires. ``None`` takes 3600."""

    @field_validator("host")
    @classmethod
    def _canonical_host(cls, value: str) -> str:
        # One spelling per host, so the same host compares equal wherever it is checked: the pattern
        # refuses a trailing dot and a port with a leading zero, and the default port is dropped here.
        name, _, port = value.partition(":")
        if len(name) > 253 or any(len(label) > 63 or label[0] == "-" or label[-1] == "-" for label in name.split(".")):
            raise ValueError(
                "the host must be a DNS name of at most 253 characters, whose labels have 1 to 63 characters "
                "and do not start or end with '-'"
            )
        if port and int(port) > 65535:
            raise ValueError("the port must be 65535 or less")
        return value.lower().removesuffix(":443")

    @field_validator("resources")
    @classmethod
    def _require_resources(cls, value: tuple[SessionGitResource, ...] | Literal["all"]) -> object:
        if value != "all" and not value:
            raise ValueError('name at least one resource, or "all"')
        return value


class SessionMistralApiBinding(BaseModel):
    """``agents.MistralApiBinding``: Mistral API access as the Session's user."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["mistral_api"] = "mistral_api"
    run_as: Literal["auto"] = "auto"
    """``"auto"``, the only value: the Session's user."""
    ttl_seconds: int = Field(default=3600, gt=_RENEWAL_MARGIN_SECONDS)
    """How long one credential lives; it is renewed before it expires."""


class SessionWorkspaceHeaderBindings(BaseModel):
    """``agents.WorkspaceHeaderBindings``: the secret-injection rules a workspace admin stored in Sandbox Proxy."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["workspace_header_bindings"] = "workspace_header_bindings"


__all__ = [
    "SessionGitProviderIntegration",
    "SessionGitResource",
    "SessionMistralApiBinding",
    "SessionWorkspaceHeaderBindings",
]
