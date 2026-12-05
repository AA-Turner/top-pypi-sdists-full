"""Sandbox Proxy integrations, as the Koyeb driver persists them and the bootstrap API takes them.

Authors write `GitHubBinding`, `MistralApiBinding` and `WorkspaceHeaderBindings`; these models are their
translation, so a definition persisted by an earlier worker keeps validating. A `git_provider` binding that
a Session's creator sets in `agent.environment` becomes a `GitProviderProxyConfig`.
"""

from collections.abc import Mapping, Sequence
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from mistralai.vibe_agents.session_workflow.session_environment import SessionGitProviderIntegration

from ..authoring.sandbox_policy import (
    GitHubBinding,
    HeaderBinding,
    MistralApiBinding,
    SandboxHeaderBinding,
    WorkspaceHeaderBindings,
)
from ..authoring.secrets import MistralSecret, SecretOrigin, workspace_secret_name
from .proxy_lifecycle import SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS


class GitHubProxyConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    type: Literal["github"] = "github"
    repo_whitelist: tuple[str, ...] = ()
    all_accessible_repos: bool = False
    ttl_seconds: int = Field(default=3600, gt=SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS)
    host: str = "github.com"

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        normalized = value.strip()
        if normalized != "github.com":
            raise ValueError(f"Sandbox Proxy currently supports only github.com; got {value!r}")
        return normalized


class MistralApiProxyConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    type: Literal["mistral-api"] = "mistral-api"
    ttl_seconds: int = Field(default=3600, gt=SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS)


class WorkspaceSecretRef(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    scope: Literal["workspace"] = "workspace"
    name: str


class SecretInjectionRule(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    host: str
    path_prefix: str = "/"
    secret_ref: WorkspaceSecretRef
    header: str
    prefix: str = ""
    suffix: str = ""


class SecretInjectionProxyConfig(BaseModel):
    """Without rules, the workspace's rules apply; with rules, only those apply."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: Literal["secret-injection"] = "secret-injection"
    rules: tuple[SecretInjectionRule, ...] = Field(default=(), exclude_if=lambda rules: not rules)


class GitProviderProxyConfig(BaseModel):
    """A `git_provider` binding a Session's creator set in `agent.environment`. Experimental.

    Sent to `/bootstrap/<provider>` in the provider-neutral scope, so Sandbox Proxy decides what each
    provider accepts and a new provider needs no change here.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: Literal["git_provider"] = "git_provider"
    access: SessionGitProviderIntegration
    ttl_seconds: int = Field(default=3600, gt=SANDBOX_PROXY_RENEWAL_MARGIN_SECONDS)


type SandboxProxyIntegration = Annotated[
    GitHubProxyConfig | MistralApiProxyConfig | SecretInjectionProxyConfig | GitProviderProxyConfig,
    Field(discriminator="type"),
]


def proxy_integrations(
    header_bindings: Sequence[SandboxHeaderBinding],
    session_git_access: Sequence[SessionGitProviderIntegration] = (),
    secret_origins: Mapping[str, SecretOrigin] | None = None,
) -> tuple[SandboxProxyIntegration, ...]:
    """Translate the header bindings and a Session's Git access that Sandbox Proxy serves into its integrations."""

    integrations: list[SandboxProxyIntegration] = []
    rules = tuple(
        _secret_injection_rule(binding, secret_origins or {})
        for binding in header_bindings
        if isinstance(binding, HeaderBinding)
    )
    if rules:
        integrations.append(SecretInjectionProxyConfig(rules=rules))
    for injection in header_bindings:
        if isinstance(injection, GitHubBinding):
            integrations.append(
                GitHubProxyConfig(
                    repo_whitelist=() if injection.repos == "all" else injection.repos,
                    all_accessible_repos=injection.repos == "all",
                    ttl_seconds=injection.ttl_seconds,
                    host=injection.host,
                )
            )
        elif isinstance(injection, MistralApiBinding):
            integrations.append(MistralApiProxyConfig(ttl_seconds=injection.ttl_seconds))
        elif isinstance(injection, WorkspaceHeaderBindings):
            integrations.append(SecretInjectionProxyConfig())
        elif not isinstance(injection, HeaderBinding):
            raise TypeError(f"Sandbox Proxy does not serve {type(injection).__name__}")
    integrations.extend(
        GitProviderProxyConfig(access=access)
        if access.ttl_seconds is None
        else GitProviderProxyConfig(access=access, ttl_seconds=access.ttl_seconds)
        for access in session_git_access
    )
    return tuple(integrations)


def _secret_injection_rule(binding: HeaderBinding, origins: Mapping[str, SecretOrigin]) -> SecretInjectionRule:
    origin = origins.get(binding.secret_name)
    workspace_name = workspace_secret_name(origin) if isinstance(origin, MistralSecret) else None
    if workspace_name is None:
        raise ValueError(f"agents.HeaderBinding secret {binding.secret_name!r} has no workspace secret reference")
    return SecretInjectionRule(
        host=binding.host,
        path_prefix=binding.path_prefix,
        secret_ref=WorkspaceSecretRef(name=workspace_name),
        header=binding.header,
        prefix=binding.prefix,
        suffix=binding.suffix,
    )


__all__ = [
    "GitHubProxyConfig",
    "GitProviderProxyConfig",
    "MistralApiProxyConfig",
    "SandboxProxyIntegration",
    "SecretInjectionProxyConfig",
    "SecretInjectionRule",
    "WorkspaceSecretRef",
    "proxy_integrations",
]
