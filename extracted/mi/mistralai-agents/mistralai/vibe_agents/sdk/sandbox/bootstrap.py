"""Private client for the public Sandbox Proxy bootstrap API."""

import time
from dataclasses import dataclass, field
from http import HTTPMethod
from typing import Any, Self

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from temporalio.exceptions import ApplicationError

from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents._http import _InternalHTTPClient
from mistralai.vibe_agents.sdk.app.config import (
    MISTRAL_API_URL_ENV_VARS,
    ControlPlaneSettings,
    SandboxProxyBootstrapSettings,
    mistral_api_url,
)
from mistralai.workflows.core.auth import TokenProvider, get_token_provider
from mistralai.workflows.core.auth.header_files import get_deployment_headers
from mistralai.workflows.core.config.config import config as workflows_config
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context
from mistralai.workflows.core.worker_client import get_worker_client
from mistralai.workflows.exceptions import WorkflowError
from mistralai.workflows.worker_client.errors import SDKError
from mistralai.workflows.worker_client.sdk import PrivateWorkerClient

from .proxy_env_file import WORKSPACE_PROXY_ENV_FILE, write_env_file_command
from .proxy_integrations import (
    GitHubProxyConfig,
    GitProviderProxyConfig,
    MistralApiProxyConfig,
    SandboxProxyIntegration,
    SecretInjectionProxyConfig,
)

MISTRAL_API_BASE_URL = "https://api.mistral.ai"
_MAX_RETRIES_AFTER_INITIAL_ATTEMPT = 2
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
# How long a sandbox goes without secret injection before asking again whether the deployment serves it.
_UNSERVED_SECRET_INJECTION_RECHECK_SECONDS = 3600

logger = get_logger(__name__)


class SandboxBootstrapError(RuntimeError):
    """Credential-free error from the Sandbox Proxy bootstrap client."""


class SandboxBootstrapRefusedError(SandboxBootstrapError):
    """The bootstrap service refused the credentials for good: asking again gets the same answer."""


class SandboxBootstrapIdentityError(SandboxBootstrapError):
    """No identity to bootstrap as, found before any request: no on-behalf-of Workflow execution token, no worker
    credentials, or no API key. Asking again in the same context gets the same answer."""


def refusal_for_temporal(error: SandboxBootstrapRefusedError) -> ApplicationError:
    """The refusal as an activity reports it: not retried, and still a refusal to the Workflow."""

    return ApplicationError(str(error), type=SandboxBootstrapRefusedError.__name__, non_retryable=True)


def is_bootstrap_refusal(error: BaseException) -> bool:
    """Whether ``error`` or one of its causes is a refusal, raised here or reported by an activity."""

    current: BaseException | None = error
    while current is not None:
        if isinstance(current, SandboxBootstrapRefusedError) or (
            isinstance(current, ApplicationError) and current.type == SandboxBootstrapRefusedError.__name__
        ):
            return True
        current = current.__cause__
    return False


class SandboxBootstrapResult(BaseModel):
    """Validated bootstrap data consumed within one sandbox effect."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    setup_env: dict[str, str]
    setup_command: str = Field(min_length=1)
    renewal_command: str = Field(min_length=1)
    runtime_env: dict[str, str]
    expires_at: int = Field(gt=0)


@dataclass(frozen=True, slots=True)
class _LocalAuthentication:
    api_key: str
    base_url: str


@dataclass(frozen=True, slots=True)
class _WorkflowTokenAuthentication:
    token_provider: TokenProvider
    base_url: str


@dataclass(frozen=True, slots=True)
class _WorkflowHeaderAuthentication:
    """Identity headers of an internal shared worker, captured when authentication is resolved."""

    headers: dict[str, str] = field(repr=False)
    base_url: str


type _WorkflowAuthentication = _WorkflowTokenAuthentication | _WorkflowHeaderAuthentication
type _CurrentAuthentication = _LocalAuthentication | _WorkflowAuthentication


class SandboxProxyBootstrapClient(_InternalHTTPClient):
    """Call public Sandbox Proxy bootstrap endpoints as the current user."""

    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str = MISTRAL_API_BASE_URL,
        timeout_seconds: float = 30.0,
        workflow_authentication: _WorkflowAuthentication | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = api_key.strip() if api_key is not None else ""
        self._workflow_authentication = workflow_authentication
        self._has_authentication = bool(self._api_key or workflow_authentication is not None)
        super().__init__(
            base_url=base_url,
            api_key=self._api_key or None,
            timeout_seconds=timeout_seconds,
            transport=transport,
        )

    @classmethod
    def from_current_environment(
        cls,
        *,
        base_url: str | None = None,
        timeout_seconds: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> Self:
        """Select API-key authentication locally and executor identity in a Workflow."""

        authentication = _resolve_current_authentication(base_url=base_url)
        if isinstance(authentication, _LocalAuthentication):
            return cls(
                api_key=authentication.api_key,
                base_url=authentication.base_url,
                timeout_seconds=timeout_seconds,
                transport=transport,
            )
        return cls(
            api_key=None,
            base_url=base_url or _configured_bootstrap_url() or authentication.base_url,
            timeout_seconds=timeout_seconds,
            workflow_authentication=authentication,
            transport=transport,
        )

    @property
    def api_url(self) -> str:
        """The Mistral API this client bootstraps on, without a trailing ``/v1``: a base URL may already name the
        API's ``/v1`` root, as ``MISTRAL_SERVER_URL`` often does."""

        return self._base_url.removesuffix("/v1")

    async def bootstrap(self, integration: SandboxProxyIntegration) -> SandboxBootstrapResult:
        """Bootstrap one configured Sandbox Proxy integration."""

        path, body = _bootstrap_request(integration)
        return await self.bootstrap_route(path, body, integration=integration)

    async def bootstrap_route(
        self, path: str, body: dict[str, Any], *, integration: SandboxProxyIntegration | None = None
    ) -> SandboxBootstrapResult:
        """POST ``body`` to the bootstrap route ``path``, such as ``/bootstrap/github``, as the current user.

        For a route the SDK has no integration for: a worker's own Blokhus volume source calls its route here, with the
        same identity, retries and refusals as an integration.
        """

        if not self._has_authentication:
            raise SandboxBootstrapIdentityError("Sandbox Proxy bootstrap requires Mistral authentication")

        try:
            response = await self.make_request(
                HTTPMethod.POST,
                path,
                retries=_MAX_RETRIES_AFTER_INITIAL_ATTEMPT,
                retries_codes=_RETRYABLE_STATUS_CODES,
                headers=await self._authorization_headers(),
                json=body,
            )
        except (SDKError, WorkflowError):
            raise SandboxBootstrapError(
                "Sandbox Proxy bootstrap could not obtain Workflow executor credentials"
            ) from None
        except httpx.TransportError:
            raise SandboxBootstrapError("Sandbox Proxy bootstrap could not reach the Mistral API") from None
        if (
            response.status_code == 404
            and integration == SecretInjectionProxyConfig()
            and _response_detail(response) in (None, _SECRET_INJECTION_UNSERVED)
        ):
            return _without_secret_injection(self.api_url)
        _raise_for_response(response, integration)
        return _parse_bootstrap_response(response)

    async def _authorization_headers(self) -> dict[str, str] | None:
        authentication = self._workflow_authentication
        if authentication is None:
            return None
        execution_token = _require_workflow_execution_token()
        async with _worker_client(authentication) as client:
            response = await client.executor_identity_token_async(execution_token=execution_token)
        return {"Authorization": f"Bearer {response.token}"}


def _worker_client(authentication: _WorkflowAuthentication) -> PrivateWorkerClient:
    if isinstance(authentication, _WorkflowTokenAuthentication):
        return get_worker_client(
            base_url=authentication.base_url,
            token_provider=authentication.token_provider,
        )
    return get_worker_client(
        base_url=authentication.base_url,
        headers=dict(authentication.headers),
    )


def _bootstrap_request(integration: SandboxProxyIntegration) -> tuple[str, dict[str, Any]]:
    if isinstance(integration, GitHubProxyConfig):
        return (
            "/bootstrap/github",
            {
                "scope": {
                    "repo_whitelist": list(integration.repo_whitelist),
                    "all_accessible_repos": integration.all_accessible_repos,
                },
                "ttl_seconds": integration.ttl_seconds,
            },
        )
    if isinstance(integration, MistralApiProxyConfig):
        # The public route takes the principals from the authenticated caller, never from the body.
        return "/bootstrap/mistral-api", {"scope": {}, "ttl_seconds": integration.ttl_seconds}
    if isinstance(integration, SecretInjectionProxyConfig):
        if not integration.rules:
            return "/bootstrap/secret-injection", {}
        return "/bootstrap/secret-injection", {
            "scope": {"rules": [rule.model_dump(mode="json") for rule in integration.rules]}
        }
    if isinstance(integration, GitProviderProxyConfig):
        access = integration.access
        scope = {
            **({} if access.connector_name is None else {"connector_name": access.connector_name}),
            "host": access.host,
            "resources": "all"
            if access.resources == "all"
            # Only what Sandbox Proxy scopes: access covers a whole repository, the branch stays with the agent.
            else [resource.model_dump(mode="json", include={"path", "resource_id"}) for resource in access.resources],
        }
        return f"/bootstrap/{access.provider}", {"scope": scope, "ttl_seconds": integration.ttl_seconds}
    raise SandboxBootstrapError(f"Unsupported Sandbox Proxy integration: {integration.type!r}")


def _resolve_current_authentication(*, base_url: str | None = None) -> _CurrentAuthentication:
    context = retrieve_context()
    if context is None:
        api_key = ControlPlaneSettings().api_key
        if not api_key:
            raise SandboxBootstrapIdentityError("Sandbox Proxy bootstrap requires MISTRAL_API_KEY")
        return _LocalAuthentication(
            api_key=api_key,
            base_url=_resolve_local_base_url(base_url),
        )

    _require_workflow_execution_token()
    resolved_base_url = (base_url or workflows_config.worker.server_url).rstrip("/")
    token_provider = get_token_provider()
    if token_provider is not None:
        return _WorkflowTokenAuthentication(token_provider=token_provider, base_url=resolved_base_url)
    headers = get_deployment_headers()
    if headers:
        return _WorkflowHeaderAuthentication(headers=dict(headers), base_url=resolved_base_url)
    raise SandboxBootstrapIdentityError("Workflow Sandbox Proxy bootstrap requires worker credentials")


def _configured_bootstrap_url() -> str | None:
    url = (SandboxProxyBootstrapSettings().url or "").strip()
    return url.rstrip("/") or None


def _resolve_local_base_url(base_url: str | None) -> str:
    if base_url is not None and base_url.strip():
        return base_url.strip().rstrip("/")
    return mistral_api_url(("MISTRAL_BASE_URL", *MISTRAL_API_URL_ENV_VARS)) or MISTRAL_API_BASE_URL


def _require_workflow_execution_token() -> str:
    context = retrieve_context()
    if context is None or not context.execution_token or not context.on_behalf_of:
        raise SandboxBootstrapIdentityError("Sandbox Proxy bootstrap requires an on-behalf-of Workflow execution token")
    return context.execution_token


def _parse_bootstrap_response(response: httpx.Response) -> SandboxBootstrapResult:
    try:
        return SandboxBootstrapResult.model_validate(response.json())
    except (ValueError, ValidationError):
        raise SandboxBootstrapError("Sandbox Proxy returned an invalid bootstrap response") from None


def _without_secret_injection(api_url: str) -> SandboxBootstrapResult:
    """Return a bootstrap that writes an empty secret-injection environment file, which every later command sources.

    Used only for the workspace's rules. With secret injection off, Sandbox Proxy serves neither the rules API nor
    the injection handler, so no workspace rule is in force. Rules set by the Session still fail the bootstrap.
    """

    logger.warning("sandbox_proxy_secret_injection_unserved", api_url=api_url)
    command = write_env_file_command(WORKSPACE_PROXY_ENV_FILE, ())
    return SandboxBootstrapResult(
        setup_env={},
        setup_command=command,
        renewal_command=command,
        runtime_env={},
        expires_at=int(time.time()) + _UNSERVED_SECRET_INJECTION_RECHECK_SECONDS,
    )


_PROXY_WITHOUT_SESSION_RULES = "secret-injection bootstrap does not accept scope"
# Sandbox Proxy's answer with secret injection turned off; a gateway without the route answers a 404 with no detail.
_SECRET_INJECTION_UNSERVED = "Unsupported bootstrap provider: secret-injection"  # noqa: S105 - an error, not a secret


def _raise_for_response(response: httpx.Response, integration: SandboxProxyIntegration | None) -> None:
    if response.status_code == 401:
        raise SandboxBootstrapRefusedError("The credentials were rejected by the Sandbox Proxy bootstrap service")
    if response.status_code == 403:
        raise SandboxBootstrapRefusedError("The credentials are not authorized to bootstrap Sandbox Proxy access")
    if response.status_code == 429:
        raise SandboxBootstrapError("Sandbox Proxy bootstrap was rate limited")
    if 400 <= response.status_code < 500:
        detail = _response_detail(response)
        if (
            detail == _PROXY_WITHOUT_SESSION_RULES
            and isinstance(integration, SecretInjectionProxyConfig)
            and integration.rules
        ):
            raise SandboxBootstrapRefusedError(
                "The Mistral API refused the sandbox's agents.HeaderBinding settings: "
                "this installation does not support agents.HeaderBinding on MistralSandbox yet"
            )
        raise SandboxBootstrapRefusedError(
            f"Sandbox Proxy bootstrap request was rejected: {detail}"
            if detail
            else "Sandbox Proxy bootstrap request was rejected"
        )
    if response.status_code >= 500:
        raise SandboxBootstrapError("Sandbox Proxy bootstrap service failed")


def _response_detail(response: httpx.Response) -> str | None:
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        return None
    return detail if isinstance(detail, str) and detail else None


__all__ = [
    "MISTRAL_API_BASE_URL",
    "SandboxBootstrapError",
    "SandboxBootstrapIdentityError",
    "SandboxBootstrapRefusedError",
    "SandboxBootstrapResult",
    "is_bootstrap_refusal",
    "refusal_for_temporal",
    "SandboxProxyBootstrapClient",
]
