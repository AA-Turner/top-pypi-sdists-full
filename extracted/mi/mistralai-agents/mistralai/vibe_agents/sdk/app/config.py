from __future__ import annotations

import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from functools import cache, lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Self, cast
from urllib.parse import urlsplit, urlunsplit

from pydantic import AliasChoices, Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from mistralai.client import SERVER_GLOBAL, SERVERS
from mistralai.vibe.harness.mistral_api import MISTRAL_API_URL_ENV_VARS
from mistralai.vibe_agents.sdk.app._unused_env import check_environment

if TYPE_CHECKING:
    from mistralai.workflows.core.auth import TokenProvider

PROJECT_RUNTIME_KEY = "[tool.mistralai.agents].runtime"
PROJECT_ENTRYPOINT_KEY = "[tool.mistralai.agents].entrypoint"
# OTel service.name for managed-agent Studio telemetry. The managed deployment does not set APP_NAME.
MANAGED_AGENT_SERVICE_NAME = "mistralai-agents"

DEFAULT_SESSION_LIFETIME_SECONDS = 86400
"""How long a Session may live by default, and how long a sandbox that no Session deadline bounds is kept."""

MANAGED_MAX_LIFETIME_LIMIT_SECONDS = 604800
"""The longest lifetime limit a worker Mistral operates may set: one week."""
MANAGED_MAX_IDLE_TIMEOUT_SECONDS = MANAGED_MAX_LIFETIME_LIMIT_SECONDS
"""The longest Session idle limit a worker Mistral operates may set: as long as its lifetime limit."""
DEFAULT_SANDBOX_RELEASE_AFTER_IDLE_SECONDS = 14400
"""How long a Session stays idle before it frees its sandbox, by default: 4 hours."""
MANAGED_MAX_SANDBOX_RELEASE_AFTER_IDLE_SECONDS = 86400
"""The longest sandbox idle limit a worker Mistral operates may set: 24 hours."""
MIN_UPGRADE_CHECK_INTERVAL_SECONDS = 60.0
"""The shortest interval between two checks for another current build of the agent, when the upgrade is on."""
MIN_CONTINUE_AS_NEW_HISTORY_BYTES = 4 * 1024 * 1024
"""The smallest history size limit a worker may set: a new run's history starts with the state it carries, up to
Temporal's 2 MiB payload limit, so a smaller limit could leave a new run already over it."""
MAX_CONTINUE_AS_NEW_HISTORY_BYTES = 40 * 1024 * 1024
"""The largest history size limit a worker may set; a Session passes its limit by up to one step, so the limit stays
below Temporal's default 50 MiB error limit."""
MIN_CONTINUE_AS_NEW_HISTORY_EVENTS = 4_096
"""The smallest history event limit a worker may set, Temporal's own default for its suggestion: a new run writes
events while it opens, so a smaller limit could leave a new run already over it."""
MAX_CONTINUE_AS_NEW_HISTORY_EVENTS = 40_000
"""The largest history event count limit a worker may set, below Temporal's default limit of 51,200 events."""
SELF_HOSTED_MAX_SESSION_LIMIT_SECONDS = 31536000
"""The longest lifetime or idle limit a self-hosted worker may set: one year."""


def is_managed_worker(env: Mapping[str, str] | None = None) -> bool:
    """Whether Mistral operates this worker, as opposed to a self-hosted one."""
    # Mistral's deployment operator sets this sentinel on every managed worker; the Workflows SDK reads it the same way.
    from mistralai.workflows.protocol.v1.workflow import MANAGED_K8S_CLUSTER_SENTINEL  # noqa: PLC0415

    return (os.environ if env is None else env).get("DEPLOYMENT_LOCATION_K8S_CLUSTER") == MANAGED_K8S_CLUSTER_SENTINEL


def mistral_api_url(names: tuple[str, ...] = MISTRAL_API_URL_ENV_VARS) -> str | None:
    """Return the first non-empty Mistral API root URL among ``names``, without a trailing slash."""
    for name in names:
        if value := os.environ.get(name, "").strip():
            return value.rstrip("/")
    return None


def mistral_api_root() -> str:
    """The Mistral API root the SDK talks to: ``MISTRAL_API_URL`` (or an alias), else the public API.

    Every default URL of the SDK (the Agents API, the runtime logs, telemetry) is built from this root,
    so one variable points the CLI and ``agents.Client`` at the same install.
    """
    return mistral_api_url() or SERVERS[SERVER_GLOBAL].rstrip("/")


def is_public_mistral_api(url: str) -> bool:
    """Whether ``url`` is on the host of the public Mistral API, as opposed to a self-hosted install."""
    return urlsplit(url).hostname == urlsplit(SERVERS[SERVER_GLOBAL]).hostname


_PUBLIC_MISTRAL_API_HOSTS = frozenset(urlsplit(server).hostname for server in SERVERS.values())


def other_install_api_root(names: tuple[str, ...] = ("MISTRAL_API_URL", "MISTRAL_SERVER_URL")) -> str | None:
    """The API root of the install that ``names`` set, or ``None`` on a public Mistral API host.

    The sandbox backends read it so that a key of that install never goes to a public Mistral host.
    ``SERVER_URL`` is not a default name: a worker can set it to an in-cluster service that serves no
    sandbox backend, so only a caller that refuses the key, rather than sends it to that root, reads it.
    The root is returned without ``/v1``, which ``MISTRAL_SERVER_URL`` often names.
    """
    url = mistral_api_url(names)
    if url is None or urlsplit(url).hostname in _PUBLIC_MISTRAL_API_HOSTS:
        return None
    return url.removesuffix("/v1")


def mistral_api_http_proxy() -> str | None:
    """The proxy for Mistral API requests, from ``MISTRAL_API_HTTP_PROXY``.

    A Sandbox Proxy sets it in a sandbox, where ``MISTRAL_API_KEY`` is a proxy credential that only
    this proxy exchanges for a real one. It is not ``HTTPS_PROXY``, so other traffic stays direct.
    """
    return os.environ.get("MISTRAL_API_HTTP_PROXY", "").strip() or None


class OtelRedactionMode(StrEnum):
    """Client-side redaction applied to Studio GenAI spans before export.

    - DEFAULT: content-oriented regex policy (redacts matched secrets/PII in values).
    - STRICT: key-oriented policy (redacts whole values for sensitive keys).
    - NONE: no redaction.

    Values mirror the Workflows OTel redaction modes so a shared env var parses either.
    """

    DEFAULT = "default"
    STRICT = "strict"
    NONE = "none"


@cache
def check_environment_once() -> None:
    """Warn once per process about ``AGENTS_SDK_`` variables no setting reads, or refuse them in strict mode.

    Not cached when it raises, so every later settings read refuses too.
    """

    check_environment(settings_classes(), renamed=RENAMED_ENV_NAMES, deprecated=DEPRECATED_ENV_NAMES)


class _CheckedSettings(BaseSettings):
    """Base of every SDK settings class, so whichever is built first checks the environment."""

    def __init__(self, *args: Any, **values: Any) -> None:
        # Before validation, so strict mode raises UnusedEnvironmentError itself, not a ValidationError.
        check_environment_once()
        super().__init__(*args, **values)


RENAMED_ENV_NAMES: dict[str, str] = {}
"""Each old variable name the SDK still reads, with the name that replaces it. Setting one warns."""

SANDBOX_API_TOKEN_ENV_NAMES = (
    "AGENTS_SDK_KOYEB_SANDBOX_API_TOKEN",
    "NUAGE_KOYEB_SANDBOX_API_TOKEN",
    "VIBE_HARNESS_KOYEB_SANDBOX_API_TOKEN",
    "KOYEB_API_TOKEN",
    "KOYEB_API_KEY",
)
"""Where a MistralSandbox reads a sandbox API token, in order. The token is deprecated, so it gets no new name."""

DEPRECATED_ENV_NAMES: dict[str, str] = dict.fromkeys(
    SANDBOX_API_TOKEN_ENV_NAMES,
    "remove the sandbox API token, and give the cloud_user role to the Mistral identity that creates "
    "the sandbox: the user of MISTRAL_API_KEY, or the deployment's service account",
)
"""Each variable the SDK still reads for a deprecated feature, with what to do instead. Setting one warns."""


def _renamed_env(name: str, *old_names: str, quiet: frozenset[str] = frozenset()) -> AliasChoices:
    """`name`, then the older names that still set it, in order; the first name set wins.

    Each old name warns when set, except the `quiet` ones: a deployment sets those for other
    readers too.
    """
    for old in old_names:
        if old not in quiet:
            RENAMED_ENV_NAMES[old] = name
    return AliasChoices(name, *old_names)


def _mistral_sandbox_env(name: str, *quiet: str) -> AliasChoices:
    """``AGENTS_SDK_MISTRAL_SANDBOX_<name>``.

    Formerly ``AGENTS_SDK_KOYEB_SANDBOX_<name>`` or ``NUAGE_KOYEB_SANDBOX_<name>``, which still set it and warn.
    """
    return _renamed_env(
        f"AGENTS_SDK_MISTRAL_SANDBOX_{name}",
        f"AGENTS_SDK_KOYEB_SANDBOX_{name}",
        f"NUAGE_KOYEB_SANDBOX_{name}",
        *quiet,
        quiet=frozenset(quiet),
    )


MISTRAL_CLOUD_SANDBOX_REGION = "nl-north-1"
"""The Mistral Cloud region a sandbox runs in by default: the only one that can block traffic."""
SELF_HOSTED_SANDBOX_REGION = "default"
"""The region a self-hosted Cloud Runtime creates, and the default there."""
_MISTRAL_OPERATED_SANDBOX_DOMAINS = ("mistral.ai", "globalaegis.net", "koyeb.com")


def _default_sandbox_region() -> str:
    if KoyebSandboxRuntimeSettings().is_self_hosted():
        return SELF_HOSTED_SANDBOX_REGION
    return MISTRAL_CLOUD_SANDBOX_REGION


class MistralSandboxDefaults(_CheckedSettings):
    """Environment defaults for the SDK-owned managed sandbox."""

    model_config = SettingsConfigDict(extra="ignore")

    # Mistral's public sandbox image, so that any Koyeb
    # organization can pull it without a registry secret. Pinned by digest, so the image changes
    # only with an SDK release.
    image: str = Field(  # type: ignore[pydantic-alias]
        default=(
            "europe-west4-docker.pkg.dev/mistral-ci/public/agents-sdk-sandbox:2026.11.19-main-57226-8514d54"
            "@sha256:72e38105a686c562a97da27d5c95634a1997962feb25be6706a8a84c5dc85084"
        ),
        validation_alias=_mistral_sandbox_env("IMAGE"),
    )
    instance_type: str = Field(default="medium", validation_alias=_mistral_sandbox_env("INSTANCE_TYPE"))  # type: ignore[pydantic-alias]
    # Regions are named by the Cloud the sandbox goes to, so the default follows that Cloud.
    region: str = Field(default_factory=_default_sandbox_region, validation_alias=_mistral_sandbox_env("REGION"))  # type: ignore[pydantic-alias]
    name_prefix: str = Field(default="unknown", validation_alias=_mistral_sandbox_env("NAME_PREFIX"))  # type: ignore[pydantic-alias]
    # Koyeb deletes the sandbox this long after it is created. Left unset, a durable Session's
    # sandbox ends when the Session can no longer run instead; this default covers a sandbox that
    # no Session deadline bounds, such as one of an in-process run.
    ttl_seconds: int = Field(  # type: ignore[pydantic-alias]
        default=DEFAULT_SESSION_LIFETIME_SECONDS, validation_alias=_mistral_sandbox_env("TTL_SECONDS")
    )
    idle_timeout_seconds: int = Field(default=0, validation_alias=_mistral_sandbox_env("IDLE_TIMEOUT_SECONDS"))  # type: ignore[pydantic-alias]
    default_exec_timeout_seconds: int = Field(  # type: ignore[pydantic-alias]
        default=30, validation_alias=_mistral_sandbox_env("DEFAULT_EXEC_TIMEOUT_SECONDS")
    )
    privileged: bool = Field(default=False, validation_alias=_mistral_sandbox_env("PRIVILEGED"))  # type: ignore[pydantic-alias]
    docker_daemon_enabled: bool = Field(default=False, validation_alias=_mistral_sandbox_env("DOCKER_DAEMON_ENABLED"))  # type: ignore[pydantic-alias]
    docker_daemon_network_mode: str = Field(  # type: ignore[pydantic-alias]
        default="auto", validation_alias=_mistral_sandbox_env("DOCKER_DAEMON_NETWORK_MODE")
    )
    enable_light_sleep: bool = Field(default=True, validation_alias=_mistral_sandbox_env("ENABLE_LIGHT_SLEEP"))  # type: ignore[pydantic-alias]
    setup_script: str | None = Field(default=None, validation_alias=_mistral_sandbox_env("SETUP_SCRIPT"))  # type: ignore[pydantic-alias]
    setup_script_timeout_seconds: int = Field(  # type: ignore[pydantic-alias]
        default=300, validation_alias=_mistral_sandbox_env("SETUP_SCRIPT_TIMEOUT_SECONDS")
    )
    readiness_max_retries: int = Field(default=10, validation_alias=_mistral_sandbox_env("READINESS_MAX_RETRIES"))  # type: ignore[pydantic-alias]
    readiness_interval_seconds: float = Field(  # type: ignore[pydantic-alias]
        default=2.0, validation_alias=_mistral_sandbox_env("READINESS_INTERVAL_SECONDS")
    )
    readiness_probe_timeout_seconds: int = Field(  # type: ignore[pydantic-alias]
        default=5, validation_alias=_mistral_sandbox_env("READINESS_PROBE_TIMEOUT_SECONDS")
    )
    wait_ready_timeout_seconds: int = Field(  # type: ignore[pydantic-alias]
        default=300, validation_alias=_mistral_sandbox_env("WAIT_READY_TIMEOUT_SECONDS")
    )
    enable_mesh: bool = Field(default=False, validation_alias=_mistral_sandbox_env("ENABLE_MESH"))  # type: ignore[pydantic-alias]
    pre_provisioned_sandbox_id: str | None = Field(  # type: ignore[pydantic-alias]
        default=None,
        validation_alias=_mistral_sandbox_env("PRE_PROVISIONED_SANDBOX_ID"),
    )

    @field_validator("setup_script", "pre_provisioned_sandbox_id", mode="before")
    @classmethod
    def _empty_string_is_unset(cls, value: object) -> object:
        return None if value == "" else value


@dataclass(frozen=True, slots=True)
class KoyebApiAccess:
    """The API host and bearer token one Koyeb SDK call uses."""

    host: str
    token: str


class MissingSandboxCredentialError(RuntimeError):
    """No credential in this process reaches the sandbox's backend; the message names the variables to set."""


_PUBLIC_MISTRAL_CLOUD_API_URL = "https://api.cloud.mistral.ai"


def _managed_worker_cloud_api_url() -> str | None:
    """The Cloud API of the platform that runs this managed worker, or None.

    A managed worker gets only the API URL, `https://api.<domain>`. Mistral names its platforms'
    Cloud API `https://api.cloud.<domain>`; a self-hosted install serves it on
    `https://cloud.<domain>`, and its managed deployments give the worker no other URL.
    """
    if not is_managed_worker():
        return None
    api_root = other_install_api_root(MISTRAL_API_URL_ENV_VARS)
    if api_root is None:
        return None
    parts = urlsplit(api_root)
    if parts.scheme != "https" or not parts.netloc.startswith("api.") or parts.path not in ("", "/"):
        return None
    domain = parts.netloc.removeprefix("api.")
    host = (parts.hostname or "").rstrip(".")
    if any(host == known or host.endswith(f".{known}") for known in _MISTRAL_OPERATED_SANDBOX_DOMAINS):
        return f"https://api.cloud.{domain}"
    return f"https://cloud.{domain}"


class KoyebSandboxRuntimeSettings(_CheckedSettings):
    """Worker-only credentials and environment for the SDK-owned Koyeb provider.

    A Koyeb API token, when set, talks to Koyeb directly. Without one, the same Koyeb API is reached
    through Mistral Cloud as the caller's Mistral identity: the worker's service account, or whoever
    holds MISTRAL_API_KEY.
    """

    model_config = SettingsConfigDict(extra="ignore", populate_by_name=True)

    # Unset: the public Mistral Cloud, which `cloud_api_url_issue` refuses for a self-hosted install's key.
    mistral_cloud_api_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AGENTS_SDK_MISTRAL_CLOUD_API_URL"),
    )
    # Set: sandbox commands and file calls go to this gateway, not to the sandbox URL the Cloud API returns,
    # which a self-hosted install may serve only inside its cluster.
    gateway_url: str | None = Field(
        default=None,
        pattern=r"^https?://[^/\s]+",
        validation_alias=AliasChoices("AGENTS_SDK_MISTRAL_SANDBOX_GATEWAY_URL"),
    )
    api_host: str = Field(
        default="https://app.koyeb.com",
        validation_alias=_mistral_sandbox_env("API_HOST", "VIBE_HARNESS_KOYEB_SANDBOX_API_HOST"),
    )
    api_token: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(*SANDBOX_API_TOKEN_ENV_NAMES),
    )
    registry_secret: str | None = Field(
        default=None,
        validation_alias=_mistral_sandbox_env("REGISTRY_SECRET", "VIBE_HARNESS_KOYEB_SANDBOX_REGISTRY_SECRET"),
    )
    extra_env: dict[str, str] = Field(
        default_factory=dict,
        validation_alias=_renamed_env(
            "AGENTS_SDK_MISTRAL_SANDBOX_EXTRA_ENV",
            "AGENTS_SDK_KOYEB_SANDBOX_EXTRA_ENV",
            "AGENTS_SDK_SANDBOX_EXTRA_ENV",
            "NUAGE_SANDBOX_EXTRA_ENV",
            quiet=frozenset({"AGENTS_SDK_SANDBOX_EXTRA_ENV"}),
        ),
    )
    # Set: claim sandboxes from this scope's service pools before creating one.
    service_pool_scope: str | None = Field(
        default=None,
        pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$",
        max_length=24,
        validation_alias=_renamed_env("AGENTS_SDK_MISTRAL_SANDBOX_POOL_SCOPE", "AGENTS_SDK_KOYEB_SERVICE_POOL_SCOPE"),
    )

    @field_validator("mistral_cloud_api_url", "gateway_url", "service_pool_scope", mode="before")
    @classmethod
    def _empty_is_unset(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value

    @property
    def cloud_api_host(self) -> str:
        if self.mistral_cloud_api_url is not None:
            return self.mistral_cloud_api_url.rstrip("/")
        return _managed_worker_cloud_api_url() or _PUBLIC_MISTRAL_CLOUD_API_URL

    def has_koyeb_token(self) -> bool:
        return self._koyeb_token() is not None

    def cloud_api_url_issue(self) -> str | None:
        """Why the Mistral credential must not go to the Mistral Cloud API, or None.

        A self-hosted install's key is refused before any call, rather than sent to the public Mistral Cloud.
        """
        if self.mistral_cloud_api_url is not None or _managed_worker_cloud_api_url() is not None:
            return None
        api_root = other_install_api_root(MISTRAL_API_URL_ENV_VARS)
        if api_root is None:
            return None
        return (
            f"The Mistral API URL names {urlsplit(api_root).hostname}, so MistralSandbox does not send its "
            f"credential to the public Mistral Cloud at {self.cloud_api_host}. Set AGENTS_SDK_MISTRAL_CLOUD_API_URL "
            "to the Cloud API of that install (https://cloud.<domain> on a self-hosted install)."
        )

    def has_credential(self) -> bool:
        return self._koyeb_token() is not None or mistral_token_provider() is not None

    def is_self_hosted(self) -> bool:
        """Whether a new sandbox goes to a self-hosted Cloud Runtime, whose install defines its regions."""
        api = self.api_host if self._koyeb_token() is not None else self.cloud_api_host
        host = (urlsplit(api).hostname or "").rstrip(".")
        return not any(host == domain or host.endswith(f".{domain}") for domain in _MISTRAL_OPERATED_SANDBOX_DOMAINS)

    def api_access(self, host: str | None = None) -> KoyebApiAccess:
        """Select the backend from the credentials, or keep `host`, the backend an existing sandbox was created on."""
        cloud_host = self.cloud_api_host
        koyeb_token = self._koyeb_token()
        uses_koyeb = koyeb_token is not None if host is None else host != cloud_host
        if uses_koyeb:
            if koyeb_token is None:
                raise MissingSandboxCredentialError(
                    f"This sandbox was created through the sandbox API at {host}; "
                    "set AGENTS_SDK_KOYEB_SANDBOX_API_TOKEN to reach it"
                )
            return KoyebApiAccess(host=host or self.api_host, token=koyeb_token)
        provider = mistral_token_provider()
        if provider is None:
            raise MissingSandboxCredentialError("MistralSandbox requires MISTRAL_API_KEY or a service-account token")
        if (issue := self.cloud_api_url_issue()) is not None:
            raise MissingSandboxCredentialError(issue)
        # Read on every call: a worker's service-account token rotates, and a sandbox outlives one token.
        return KoyebApiAccess(host=cloud_host, token=provider.get_token())

    def _koyeb_token(self) -> str | None:
        # An empty variable still parses as a SecretStr, and Koyeb then rejects every request.
        if self.api_token is None:
            return None
        return self.api_token.get_secret_value().strip() or None


def mistral_token_provider() -> TokenProvider | None:
    from mistralai.workflows.core.auth import get_token_provider  # noqa: PLC0415

    return get_token_provider()


class SandboxProxyBootstrapSettings(_CheckedSettings):
    """Where a Workflow worker sends Sandbox Proxy bootstrap requests, when it differs from the Workflows API."""

    model_config = SettingsConfigDict(extra="ignore", populate_by_name=True)

    url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AGENTS_SDK_SANDBOX_PROXY_BOOTSTRAP_URL", "MISTRAL_PUBLIC_API_URL"),
    )


class SandboxProxySettings(_CheckedSettings):
    """Legacy worker configuration retained while existing proxy activities drain."""

    model_config = SettingsConfigDict(extra="ignore", populate_by_name=True)

    # Only the NUAGE_ names warn: the others are shared with the proxy's other readers.
    url: str | None = Field(
        default=None,
        validation_alias=_renamed_env(
            "AGENTS_SDK_SANDBOX_PROXY_URL",
            "VIBE_HARNESS_SANDBOX_PROXY_URL",
            "NUAGE_SANDBOX_PROXY_URL",
            "GITHUB_INTEGRATION_GIT_PROXY_PUBLIC_URL",
            "GIT_HTTP_PROXY_PUBLIC_URL",
            quiet=frozenset(
                {
                    "VIBE_HARNESS_SANDBOX_PROXY_URL",
                    "GITHUB_INTEGRATION_GIT_PROXY_PUBLIC_URL",
                    "GIT_HTTP_PROXY_PUBLIC_URL",
                }
            ),
        ),
    )
    ca_cert: SecretStr | None = Field(
        default=None,
        validation_alias=_renamed_env(
            "AGENTS_SDK_SANDBOX_PROXY_CA_CERT",
            "VIBE_HARNESS_SANDBOX_PROXY_CA_CERT",
            "NUAGE_SANDBOX_PROXY_CA_CERT",
            "GITHUB_INTEGRATION_GIT_PROXY_CA_CERT",
            "GIT_HTTP_PROXY_CA_CERT",
            quiet=frozenset(
                {
                    "VIBE_HARNESS_SANDBOX_PROXY_CA_CERT",
                    "GITHUB_INTEGRATION_GIT_PROXY_CA_CERT",
                    "GIT_HTTP_PROXY_CA_CERT",
                }
            ),
        ),
    )
    signing_secret: SecretStr | None = Field(
        default=None,
        validation_alias=_renamed_env(
            "AGENTS_SDK_SANDBOX_PROXY_TOKEN_SIGNING_SECRET",
            "VIBE_HARNESS_SANDBOX_PROXY_TOKEN_SIGNING_SECRET",
            "NUAGE_SANDBOX_PROXY_TOKEN_SIGNING_SECRET",
            "GITHUB_INTEGRATION_GIT_CREDENTIAL_TOKEN_SIGNING_SECRET",
            "GITHUB_INTEGRATION_GIT_PROXY_TOKEN_SIGNING_SECRET",
            "GIT_HTTP_PROXY_TOKEN_SIGNING_SECRET",
            quiet=frozenset(
                {
                    "VIBE_HARNESS_SANDBOX_PROXY_TOKEN_SIGNING_SECRET",
                    "GITHUB_INTEGRATION_GIT_CREDENTIAL_TOKEN_SIGNING_SECRET",
                    "GITHUB_INTEGRATION_GIT_PROXY_TOKEN_SIGNING_SECRET",
                    "GIT_HTTP_PROXY_TOKEN_SIGNING_SECRET",
                }
            ),
        ),
    )

    def require(self) -> tuple[str, str, str]:
        missing = [
            name
            for name, value in (
                ("URL", self.url),
                ("CA certificate", self.ca_cert),
                ("signing secret", self.signing_secret),
            )
            if value is None
        ]
        if missing:
            raise RuntimeError(f"Sandbox proxy is incomplete; missing: {', '.join(missing)}")
        return (
            cast(str, self.url),
            cast(SecretStr, self.ca_cert).get_secret_value(),
            cast(SecretStr, self.signing_secret).get_secret_value(),
        )


# How long an approval or a client tool call waits for the app's answer, unless
# AGENTS_SDK_CALLBACK_TIMEOUT_SECONDS sets another value.
DEFAULT_CALLBACK_TIMEOUT = timedelta(hours=1)
# Koyeb create may consume its whole start-to-close window on every attempt. Setup then
# runs as its own activity. The provisioning budget must outlast both, plus proxy and hooks,
# or eager Session open fails while those provider operations would still succeed.
# Setup retries on a new sandbox share this budget.
KOYEB_SANDBOX_CREATE_ATTEMPT_TIMEOUT = timedelta(minutes=15)
KOYEB_SANDBOX_CREATE_MAX_ATTEMPTS = 6
KOYEB_SANDBOX_SETUP_ACTIVITY_TIMEOUT = timedelta(hours=1)
KOYEB_SANDBOX_SETUP_FRESH_SANDBOX_ATTEMPTS = 3
_SANDBOX_PROVISIONING_OTHER_STEPS_BUDGET = timedelta(minutes=15)
DEFAULT_SANDBOX_PROVISIONING_TIMEOUT = (
    KOYEB_SANDBOX_CREATE_ATTEMPT_TIMEOUT * KOYEB_SANDBOX_CREATE_MAX_ATTEMPTS
    + KOYEB_SANDBOX_SETUP_ACTIVITY_TIMEOUT
    + _SANDBOX_PROVISIONING_OTHER_STEPS_BUDGET
)
# The harness's own default (STICKY_SANDBOX_PICKUP_TIMEOUT), kept here so reading the settings
# does not import the Workflows host.
DEFAULT_SANDBOX_PICKUP_TIMEOUT = timedelta(minutes=2)


class TelemetrySettings(_CheckedSettings):
    # Kept apart from AppSettings so the HTTP clients can read the switch without AppSettings'
    # cross-field validation, which a client that never runs a session has no reason to satisfy.
    model_config = SettingsConfigDict(env_prefix="AGENTS_SDK_", extra="ignore")

    # Off means: emit no SDK telemetry, and ask the control plane to flag the events it emits for this
    # caller so they stay out of product analytics. Set it in tests and CI.
    telemetry_enabled: bool = True
    telemetry_server_url: str = Field(
        default_factory=mistral_api_root,
        validation_alias="AGENTS_SDK_TELEMETRY_SERVER_URL",
    )


ALBE_INTERNAL_SERVICE_NAME_MISSING = (
    "AGENTS_SDK_ALBE_INTERNAL_SERVICE_NAME must be set when the worker acts as its sessions' callers: "
    "set it to the service name of the worker's service account."
)


class AppSettings(TelemetrySettings):
    # Config for the file-defined-agent runtime, owned by this SDK (env prefix AGENTS_SDK_).
    model_config = SettingsConfigDict(env_prefix="AGENTS_SDK_", extra="ignore")

    # Temporal's execution timeout, across every Continue-As-New run. A backstop only: the
    # lifetime and idle limits below end the Session first, through its normal terminal path.
    execution_timeout_seconds: float = Field(default=604800.0, gt=0.0)
    # Longest a Session may live, counted from its first run: at most one week on a managed worker,
    # one year on a self-hosted one, whatever the execution timeout.
    lifetime_limit_seconds: float = Field(
        default=float(DEFAULT_SESSION_LIFETIME_SECONDS), gt=0.0, le=float(SELF_HOSTED_MAX_SESSION_LIMIT_SECONDS)
    )
    # Longest a Session may stay idle before it ends; deployment configuration only, never set per
    # Session. Idle means no Turn runs or waits to run, or every unfinished Action of the running Turn
    # waits for the user or the app. A Session is never idle while one of its direct children is
    # starting or running a Turn. At most a week on a managed worker, one year on a self-hosted one.
    idle_timeout_seconds: float = Field(
        default=float(DEFAULT_SESSION_LIFETIME_SECONDS), gt=0.0, le=float(SELF_HOSTED_MAX_SESSION_LIMIT_SECONDS)
    )
    # How long a Session stays idle, as above, before it frees its Mistral sandbox's compute and stays
    # open; today that deletes the sandbox, and the next sandbox operation creates a new one. The
    # Session decides it, only when no Turn and no child Session uses the sandbox, unlike the
    # provider's own timer on sandbox traffic (`MistralSandbox(idle_timeout_seconds=...)`). A child
    # Session, which borrows its root's sandbox, ends instead. At most 24 hours on a managed worker.
    sandbox_release_after_idle_seconds: float = Field(
        default=float(DEFAULT_SANDBOX_RELEASE_AFTER_IDLE_SECONDS),
        gt=0.0,
        le=float(SELF_HOSTED_MAX_SESSION_LIMIT_SECONDS),
    )
    # How long a Session stopped at a limit may take to end before it is force-ended.
    limit_grace_seconds: float = Field(default=300.0, gt=0.0)
    # On by default so idle Sessions on a versioned worker leave old builds; 0 keeps them there (worker-settings.mdx).
    # Change it only with a new worker build ID: a run replayed under another value can take another path.
    upgrade_check_interval_seconds: float = Field(default=3600.0, ge=0.0, allow_inf_nan=False)
    # When a Session continues as new to keep its history small. Unset (the default), it follows Temporal's
    # suggestion, about 4 MiB or 4,096 events on a default server. Set together, it ignores the suggestion and
    # continues as new once its history reaches either size, in bytes, or count, in events, checked between steps:
    # a larger history means fewer runs per Session, but a longer replay when the worker reloads it. Change them
    # only with a new worker build ID: a run replayed under other values can take another path.
    continue_as_new_history_bytes: int | None = Field(
        default=None, ge=MIN_CONTINUE_AS_NEW_HISTORY_BYTES, le=MAX_CONTINUE_AS_NEW_HISTORY_BYTES
    )
    continue_as_new_history_events: int | None = Field(
        default=None, ge=MIN_CONTINUE_AS_NEW_HISTORY_EVENTS, le=MAX_CONTINUE_AS_NEW_HISTORY_EVENTS
    )
    # What a Session's continued Workflow run does when this worker's agent differs from the one
    # the Session saved, as after a deploy changed it: "adopt" refreshes the Session to this
    # worker's agent, "keep" runs the saved one. Either way, what this worker's code lost (a tool,
    # a hook, a built-in) never fails the Session: it shows one error notice. Change it only with a
    # new worker build ID: a run opened under one value and replayed under the other can take
    # another path at its open.
    agent_on_upgrade: Literal["adopt", "keep"] = "adopt"
    # How long an approval or a client tool call waits for the app's answer before the call fails.
    # Must stay strictly below execution_timeout so the wait ends here, not at the Temporal timeout.
    callback_timeout_seconds: float = Field(default=DEFAULT_CALLBACK_TIMEOUT.total_seconds(), gt=0.0)
    # Bounds the whole sandbox provisioning sequence (create, proxy, setup, hooks) across
    # provider retries. The default outlasts every Koyeb create attempt and the setup
    # activity. Exceeding it fails provisioning like any other setup error.
    sandbox_provisioning_timeout_seconds: float = Field(
        default=DEFAULT_SANDBOX_PROVISIONING_TIMEOUT.total_seconds(), gt=0.0
    )
    # How long a call to a sandbox that lives on one worker (Bashkit, local Docker, local host)
    # waits for that worker to take it before the sandbox counts as lost and is set up again on a
    # running worker. Shorter ends the wait after a worker restart sooner; longer spares a live
    # worker whose activity slots stay busy from losing its sandbox when another worker answers
    # for it (a worker that answers for itself keeps the call waiting). Safe to change on a running
    # deployment: Temporal does not compare the timeout when it replays a history.
    # At least a millisecond, which a timedelta still holds, and below execution_timeout like the
    # other waits: a value the Session's workflow cannot use would fail every Session, not this one.
    sandbox_pickup_timeout_seconds: float = Field(default=DEFAULT_SANDBOX_PICKUP_TIMEOUT.total_seconds(), ge=0.001)
    steer_input_enabled: bool = Field(default=True)
    # Only workers Mistral operates export to the internal Mimir the agent-runtime alerts read.
    runtime_metrics_enabled: bool = False
    # Also read from the provider's own variable names, which a worker deployment sets for the gateway.
    completion_gateway_api_base: str = Field(  # type: ignore[pydantic-alias]
        default_factory=lambda: mistral_api_url() or "",
        validation_alias=AliasChoices("AGENTS_SDK_COMPLETION_GATEWAY_API_BASE", "MISTRAL_PROVIDER_API_BASE"),
    )
    completion_gateway_api_key_env_var: str = Field(  # type: ignore[pydantic-alias]
        default="MISTRAL_API_KEY",
        validation_alias=AliasChoices(
            "AGENTS_SDK_COMPLETION_GATEWAY_API_KEY_ENV_VAR",
            "MISTRAL_PROVIDER_API_KEY_ENV_VAR",
        ),
    )
    # Attempts a model call makes for a temporary model failure (a 5xx, an overload) that showed no
    # output yet. The Harness Workflow completion activity reads AGENTS_SDK_COMPLETION_MAX_ATTEMPTS
    # itself, when the worker imports it, because its Temporal retry policy is fixed then.
    completion_max_attempts: int = Field(default=3, ge=1)
    # Authenticate completions as the Session's caller via identity headers rather than with an API
    # key of the worker's own. Only the internal completion gateway honours those headers, so this
    # stays off by default for `agents serve`, which runs against a personal key and no gateway.
    # Also read from the deployment-wide name, so one switch covers every worker of a deployment.
    use_identity_headers: bool = Field(  # type: ignore[pydantic-alias]
        default=False,
        validation_alias=AliasChoices("AGENTS_SDK_USE_IDENTITY_HEADERS", "MISTRAL_USE_IDENTITY_HEADERS"),
    )
    albe_api_url: str = Field(  # type: ignore[pydantic-alias]
        default="http://albe",
        validation_alias=AliasChoices("AGENTS_SDK_ALBE_API_URL", "ALBE_API_URL"),
    )
    # The service name the identity service maps this worker's service account to, sent on each call to it.
    # No default and no alias of another worker's `ALBE_INTERNAL_SERVICE_NAME`: a worker never names itself as another.
    albe_internal_service_name: str | None = Field(
        default=None,
        min_length=1,
        validation_alias="AGENTS_SDK_ALBE_INTERNAL_SERVICE_NAME",
    )
    # Kill-switch for GenAI tracing, on by default like Workflows telemetry. It covers worker
    # Sessions and, when they opt in, local Sessions.
    studio_tracing_enabled: bool = True
    # Opt-in GenAI tracing of local Sessions, through the Observability SDK the process configured.
    local_tracing_enabled: bool = False
    # Whether GenAI spans carry prompt/response content (redaction still applies). On by default on
    # workers; a local Session includes content only when this is set explicitly.
    studio_tracing_include_content: bool = True
    # Applies only where the SDK configures the Observability SDK: a worker, never a local Session.
    studio_tracing_redaction: OtelRedactionMode = OtelRedactionMode.DEFAULT

    @model_validator(mode="after")
    def _validate_limits_end_before_temporal(self) -> Self:
        # Temporal must never be the one to end a Session, even once a stop at a limit takes its
        # whole grace period.
        if self.lifetime_limit_seconds + self.limit_grace_seconds >= self.execution_timeout_seconds:
            raise ValueError(
                "AGENTS_SDK_LIFETIME_LIMIT_SECONDS plus AGENTS_SDK_LIMIT_GRACE_SECONDS must be strictly less than "
                "AGENTS_SDK_EXECUTION_TIMEOUT_SECONDS: set AGENTS_SDK_EXECUTION_TIMEOUT_SECONDS above "
                f"{self.lifetime_limit_seconds + self.limit_grace_seconds:.0f}"
            )
        return self

    @model_validator(mode="after")
    def _validate_upgrade_check_interval(self) -> Self:
        # Each check is a Workflow task for every idle Session, so a short interval only loads the worker.
        if 0 < self.upgrade_check_interval_seconds < MIN_UPGRADE_CHECK_INTERVAL_SECONDS:
            raise ValueError(
                "AGENTS_SDK_UPGRADE_CHECK_INTERVAL_SECONDS is 0, which turns the upgrade off, or at least "
                f"{MIN_UPGRADE_CHECK_INTERVAL_SECONDS:.0f}"
            )
        return self

    @model_validator(mode="after")
    def _validate_continue_as_new_history(self) -> Self:
        # One alone would let the history grow on the other axis until Temporal fails the Session.
        if (self.continue_as_new_history_bytes is None) != (self.continue_as_new_history_events is None):
            raise ValueError(
                "Set AGENTS_SDK_CONTINUE_AS_NEW_HISTORY_BYTES and AGENTS_SDK_CONTINUE_AS_NEW_HISTORY_EVENTS together, "
                "or neither to follow Temporal's suggestion"
            )
        return self

    @model_validator(mode="after")
    def _validate_managed_worker_limits(self) -> Self:
        # A self-hosted worker may keep Sessions up to a year; Mistral's workers keep the product limits.
        if not is_managed_worker():
            return self
        if self.lifetime_limit_seconds > MANAGED_MAX_LIFETIME_LIMIT_SECONDS:
            raise ValueError(
                f"AGENTS_SDK_LIFETIME_LIMIT_SECONDS is at most {MANAGED_MAX_LIFETIME_LIMIT_SECONDS} on a managed worker"
            )
        if self.idle_timeout_seconds > MANAGED_MAX_IDLE_TIMEOUT_SECONDS:
            raise ValueError(
                f"AGENTS_SDK_IDLE_TIMEOUT_SECONDS is at most {MANAGED_MAX_IDLE_TIMEOUT_SECONDS} on a managed worker"
            )
        if self.sandbox_release_after_idle_seconds > MANAGED_MAX_SANDBOX_RELEASE_AFTER_IDLE_SECONDS:
            raise ValueError(
                "AGENTS_SDK_SANDBOX_RELEASE_AFTER_IDLE_SECONDS is at most "
                f"{MANAGED_MAX_SANDBOX_RELEASE_AFTER_IDLE_SECONDS} on a managed worker"
            )
        return self

    @model_validator(mode="after")
    def _validate_callback_wait_below_execution(self) -> Self:
        if self.callback_timeout_seconds >= self.execution_timeout_seconds:
            raise ValueError("callback_timeout_seconds must be strictly less than execution_timeout_seconds")
        return self

    @model_validator(mode="after")
    def _validate_sandbox_provisioning_below_execution(self) -> Self:
        if self.sandbox_provisioning_timeout_seconds >= self.execution_timeout_seconds:
            raise ValueError(
                "sandbox_provisioning_timeout_seconds must be strictly less than execution_timeout_seconds"
            )
        return self

    @model_validator(mode="after")
    def _validate_sandbox_pickup_below_execution(self) -> Self:
        if self.sandbox_pickup_timeout_seconds >= self.execution_timeout_seconds:
            raise ValueError("sandbox_pickup_timeout_seconds must be strictly less than execution_timeout_seconds")
        return self

    @model_validator(mode="after")
    def _validate_identity_headers_name_a_gateway(self) -> Self:
        if self.use_identity_headers and not self.completion_gateway_api_base.strip():
            raise ValueError(
                "AGENTS_SDK_USE_IDENTITY_HEADERS requires AGENTS_SDK_COMPLETION_GATEWAY_API_BASE "
                "(or MISTRAL_PROVIDER_API_BASE, or MISTRAL_API_URL): identity headers replace the completion API key, "
                "and only the internal completion gateway honours them"
            )
        return self

    @property
    def execution_timeout(self) -> timedelta:
        return timedelta(seconds=self.execution_timeout_seconds)

    @property
    def callback_timeout(self) -> timedelta:
        return timedelta(seconds=self.callback_timeout_seconds)

    @property
    def completion_gateway_server_url(self) -> str | None:
        if not self.completion_gateway_api_base:
            return None
        parsed = urlsplit(self.completion_gateway_api_base)
        if not parsed.scheme or not parsed.netloc:
            return self.completion_gateway_api_base.rstrip("/")
        return urlunsplit((parsed.scheme, parsed.netloc, "", "", ""))

    @property
    def required_albe_internal_service_name(self) -> str:
        """The worker's service name, sent to the identity service and to the Agents API.

        Raises when the name is not set. A worker that needs it checks it at startup.
        """
        if self.albe_internal_service_name is None:
            raise RuntimeError(ALBE_INTERNAL_SERVICE_NAME_MISSING)
        return self.albe_internal_service_name

    @property
    def albe_caller_headers(self) -> dict[str, str]:
        """The header that tells the identity service which service calls it."""
        return {"x-internal-service": self.required_albe_internal_service_name}


class ControlPlaneSettings(_CheckedSettings):
    # Split out of DeploySettings so `serve` can read these without tripping the api-key validator: a
    # Mistral Cloud worker has no API key, and does not register itself.
    model_config = SettingsConfigDict(env_prefix="AGENTS_SDK_", extra="ignore")

    # The public Agents API route below the Mistral API root, the rule `agents.Client` follows, so a
    # self-hosted install needs only MISTRAL_API_URL. The same service is also reachable in-cluster on
    # a root-mounted private route; point this at that one only for QA. Code that must tell an operator
    # override from this default reads `model_fields_set`.
    deploy_control_plane_url: str = Field(default_factory=lambda: f"{mistral_api_root()}/v2/agents")
    mistral_api_key: str = Field(  # type: ignore[pydantic-alias]
        default="", validation_alias=AliasChoices("MISTRAL_API_KEY", "PROD_MISTRAL_API_KEY")
    )
    # The release of the code `agents serve` runs, such as the commit an image was built from. A restart
    # with the same configuration and code version keeps its agent. Unset, the SDK hashes the project.
    code_version: str = ""

    @property
    def api_key(self) -> str:
        return self.mistral_api_key.strip()


class AuthenticatedControlPlaneSettings(ControlPlaneSettings):
    """Control plane settings for a command that calls the Agents API, so both values must be set."""

    @model_validator(mode="after")
    def _validate_required_control_plane_settings(self) -> Self:
        if not self.deploy_control_plane_url.strip():
            raise ValueError("AGENTS_SDK_DEPLOY_CONTROL_PLANE_URL must be set")
        if not self.api_key:
            raise ValueError("MISTRAL_API_KEY must be set")
        return self


class DeploySettings(AuthenticatedControlPlaneSettings):
    deploy_wait_timeout_seconds: float = Field(default=300.0, gt=0.0)
    deploy_poll_interval_seconds: float = Field(default=3.0, gt=0.0)
    # The Workflows API's deployments, whose `/{name}/logs` route serves a managed worker's stdout and stderr:
    # `agents logs` reads it, and so does `agents deploy` when the worker fails to start.
    deploy_workflow_deployments_url: str = Field(
        default_factory=lambda: f"{mistral_api_root()}/v1/workflows/deployments"
    )


class SettingsError(ValueError):
    """Raised when the environment does not configure a command; the message names what to set."""


def _load[T: BaseSettings](settings_type: type[T]) -> T:
    try:
        return settings_type()
    except ValidationError as exc:
        raise SettingsError("; ".join(str(item["msg"]).removeprefix("Value error, ") for item in exc.errors())) from exc


def load_control_plane_settings() -> AuthenticatedControlPlaneSettings:
    """The control plane URL and API key, for commands that only call the Agents API.

    Unlike ``load_deploy_settings`` this leaves the deploy-only values unvalidated, so a bad deploy
    timeout does not block a command that never waits on a deploy.
    """
    return _load(AuthenticatedControlPlaneSettings)


def load_deploy_settings() -> DeploySettings:
    return _load(DeploySettings)


class SessionClientSettings(_CheckedSettings):
    """How a client starts a Session: its readiness budget, separate from Workflow and HTTP timeouts,
    and whether a source the Session starts without fails the start."""

    model_config = SettingsConfigDict(env_prefix="AGENTS_SDK_", extra="ignore")

    session_startup_timeout_seconds: float = Field(default=900.0, gt=0.0, allow_inf_nan=False)
    strict_sources: bool = False
    """``AGENTS_SDK_STRICT_SOURCES``: raise at session start when an MCP server or a connector cannot
    be used, rather than start without it behind a notice."""

    @field_validator("strict_sources", mode="before")
    @classmethod
    def _empty_is_off(cls, value: object) -> object:
        # Read like AGENTS_SDK_STRICT_SETTINGS, where an empty value is off.
        return False if isinstance(value, str) and not value.strip() else value


class ContentEncryptionSettings(_CheckedSettings):
    """The worker's key of encrypted Sessions. Experimental.

    A session client takes its keys in code and never reads these. Each value is a hex AES key, as the
    Workflows payload encryption keys are. The previous key only opens what the key before a rotation sealed.
    """

    model_config = SettingsConfigDict(env_prefix="AGENTS_SDK_", extra="ignore")

    encryption_key: SecretStr | None = None
    encryption_previous_key: SecretStr | None = None


class WorkflowsClientSettings(_CheckedSettings):
    # Retry policy the SDK applies to its Workflows API client. get_mistral_client() ships without one,
    # so without this a single transient transport error fails a serve-registration or execution read.
    model_config = SettingsConfigDict(env_prefix="AGENTS_SDK_", extra="ignore")

    retry_initial_interval_ms: int = Field(default=500, gt=0)
    retry_max_interval_ms: int = Field(default=10000, gt=0)
    retry_exponent: float = Field(default=1.5, gt=0.0)
    retry_max_elapsed_time_ms: int = Field(default=60000, gt=0)


class WebFetchSettings(_CheckedSettings):
    """The egress proxy that ``agents.pattern.tool.web_fetch`` sends every request through."""

    model_config = SettingsConfigDict(extra="ignore")

    egress_proxy_url: str | None = Field(  # type: ignore[pydantic-alias]
        default=None,
        validation_alias=_renamed_env(
            "AGENTS_SDK_WEB_FETCH_EGRESS_PROXY_URL", "MISTRAL_AGENTS_WEBSEARCH_EGRESS_PROXY_URL"
        ),
    )

    @field_validator("egress_proxy_url", mode="before")
    @classmethod
    def _empty_is_unset(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value


@lru_cache
def get_app_settings() -> AppSettings:
    return AppSettings()


def settings_classes() -> tuple[type[BaseSettings], ...]:
    """Every settings class here, so each environment variable they read counts as used."""

    return tuple(
        value
        for value in globals().values()
        if isinstance(value, type) and issubclass(value, BaseSettings) and value.__module__ == __name__
    )


def _read_agents_table(root: Path) -> tuple[dict[str, object], Path] | None:
    pyproject = Path(root) / "pyproject.toml"
    if not pyproject.is_file():
        return None
    try:
        parsed = tomllib.loads(pyproject.read_text())
    except (OSError, tomllib.TOMLDecodeError) as exc:
        # Not ignorable: the unreadable file may be the one declaring the backend or the entrypoint.
        raise ValueError(f"Cannot read {pyproject}: {exc}") from exc
    tool = parsed.get("tool")
    mistralai = tool.get("mistralai") if isinstance(tool, dict) else None
    agents = mistralai.get("agents") if isinstance(mistralai, dict) else None
    if not isinstance(agents, dict):
        return None
    return agents, pyproject


def read_project_entrypoint_from_pyproject(root: Path) -> str | None:
    """Read the ``module:attr`` entrypoint a project declares, or None if it declares none.

    Raises ValueError for an unreadable file or a non-string value; callers choose how to report it.
    """

    table = _read_agents_table(root)
    if table is None:
        return None
    agents, pyproject = table
    declared = agents.get("entrypoint")
    if declared is None:
        return None
    if not isinstance(declared, str) or not declared.strip():
        raise ValueError(f"{PROJECT_ENTRYPOINT_KEY} in {pyproject} must be a non-empty string.")
    return declared.strip()


def reject_project_runtime_declaration(root: Path) -> None:
    """Raise if an agent project still declares a backend to run on.

    There is one runtime, so the key selects nothing. It is an error rather than an ignored leftover
    because a project pinned to the retired `"nuage"` would otherwise come up on the Harness and
    behave unlike what it declares.
    """

    table = _read_agents_table(root)
    if table is None:
        return
    agents, pyproject = table
    if "runtime" not in agents:
        return
    raise ValueError(
        f"{PROJECT_RUNTIME_KEY} in {pyproject} is no longer supported: the SDK runs on the Unified "
        "Harness and there is nothing to select. Remove the key."
    )
