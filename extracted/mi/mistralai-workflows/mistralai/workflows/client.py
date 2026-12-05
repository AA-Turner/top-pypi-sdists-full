from collections.abc import Mapping
from typing import Callable, NamedTuple, Type, TypeVar

import httpx
from mistralai.client import Mistral
from mistralai.extra.observability.telemetry import configure_telemetry
from pydantic import BaseModel

from mistralai.workflows._mistral_http import MISTRAL_HTTP, HttpBackend
from mistralai.workflows._version import USER_AGENT
from mistralai.workflows.core import _http_transport as http_transport
from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.auth import RunAs, TokenProvider, get_token_provider
from mistralai.workflows.core.auth.header_files import (
    get_deployment_header_names,
    get_deployment_headers,
    get_header_files,
)
from mistralai.workflows.core.config.config import config
from mistralai.workflows.core.logging import extract_error_context
from mistralai.workflows.exceptions import WorkflowError
from mistralai.workflows.hooks.cross_origin_auth_guard import (
    AsyncCrossOriginAuthGuardHook,
    CrossOriginAuthGuardHook,
)
from mistralai.workflows.hooks.executor_credentials_hook import (
    AsyncExecutorCredentialsHook,
    SyncExecutorCredentialsHook,
)
from mistralai.workflows.hooks.header_files_hook import AsyncRefreshHeaderFilesHook, RefreshHeaderFilesHook
from mistralai.workflows.hooks.metadata_hook import inject_metadata, inject_metadata_async
from mistralai.workflows.hooks.token_provider_hook import (
    AsyncTokenProviderHook,
    TokenProviderHook,
)

logger = get_logger(__name__)


def _get_headers(
    headers: httpx.Headers | dict[str, str] | None = None,
    http: HttpBackend = MISTRAL_HTTP,
) -> httpx.Headers:
    headers = (
        headers
        if isinstance(headers, http.Headers)
        else http.Headers(headers if headers is not None else get_deployment_headers())
    )
    headers.setdefault("User-Agent", USER_AGENT)
    return headers


class _ClientHeaders(NamedTuple):
    client: httpx.Headers
    deployment: Mapping[str, str]


def _resolve_client_headers(
    headers: httpx.Headers | dict[str, str] | None,
    run_as: RunAs,
    http: HttpBackend = MISTRAL_HTTP,
) -> _ClientHeaders:
    if headers is not None:
        return _ClientHeaders(_get_headers(headers, http), {})
    if run_as == RunAs.AUTO:
        # MISTRAL_API_HEADERS authenticate the deployment; never send them alongside an executor JWT.
        return _ClientHeaders(_get_headers({}, http), get_deployment_headers())
    if run_as == RunAs.EXECUTOR:
        return _ClientHeaders(_get_headers({}, http), {})
    return _ClientHeaders(_get_headers(None, http), {})


class _HookVariants(NamedTuple):
    metadata: Callable
    auth: type[AsyncTokenProviderHook] | type[TokenProviderHook]
    executor: type[AsyncExecutorCredentialsHook] | type[SyncExecutorCredentialsHook]
    guard: type[AsyncCrossOriginAuthGuardHook] | type[CrossOriginAuthGuardHook]
    refresh_header_files: type[AsyncRefreshHeaderFilesHook] | type[RefreshHeaderFilesHook]


_ASYNC_HOOKS = _HookVariants(
    metadata=inject_metadata_async,
    auth=AsyncTokenProviderHook,
    executor=AsyncExecutorCredentialsHook,
    guard=AsyncCrossOriginAuthGuardHook,
    refresh_header_files=AsyncRefreshHeaderFilesHook,
)
_SYNC_HOOKS = _HookVariants(
    metadata=inject_metadata,
    auth=TokenProviderHook,
    executor=SyncExecutorCredentialsHook,
    guard=CrossOriginAuthGuardHook,
    refresh_header_files=RefreshHeaderFilesHook,
)


def _get_hooks(
    is_async: bool,
    *,
    run_as: RunAs,
    server_url: str | None = None,
    token_provider: TokenProvider | None = None,
    executor_credentials_server_url: str | None = None,
    executor_credentials_headers: dict[str, str] | None = None,
    deployment_headers: Mapping[str, str] | None = None,
) -> dict[str, list]:
    hooks = _ASYNC_HOOKS if is_async else _SYNC_HOOKS
    request_hooks: list = [hooks.metadata]
    pool_wait_cap = http_transport.pool_wait_cap(is_async)
    if pool_wait_cap is not None:
        request_hooks.append(pool_wait_cap)
    if run_as == RunAs.AUTO:
        request_hooks.append(
            hooks.executor(
                server_url=executor_credentials_server_url or server_url or "",
                token_provider=token_provider,
                run_as=run_as,
                headers=executor_credentials_headers,
                deployment_headers=deployment_headers,
            )
        )
    elif run_as == RunAs.EXECUTOR:
        if not server_url:
            raise WorkflowError(
                "Executor identity requires server_url",
                non_retryable=True,
            )
        logger.info("ExecutorCredentialsHook registered, using the executor's identity")
        request_hooks.append(
            hooks.executor(
                server_url=executor_credentials_server_url or server_url,
                token_provider=token_provider,
                run_as=run_as,
                headers=executor_credentials_headers,
            )
        )
    elif token_provider is not None:
        request_hooks.append(hooks.auth(token_provider))
    header_files = get_header_files()
    if header_files is not None:
        request_hooks.append(hooks.refresh_header_files(header_files))
    # Strip credentials on cross-origin redirect hops. MUST stay last so it runs after every
    # credential-setting hook above; otherwise a later hook would re-add the headers it just removed.
    request_hooks.append(
        hooks.guard(server_url or config.worker.server_url, credential_headers=get_deployment_header_names())
    )
    return {"request": request_hooks}


def _get_sync_client(
    timeout: float | None = None,
    *,
    run_as: RunAs,
    token_provider: TokenProvider | None = None,
    headers: httpx.Headers | dict[str, str] | None = None,
    server_url: str | None = None,
    api_key: str | None = None,
    executor_credentials_server_url: str | None = None,
    executor_credentials_headers: dict[str, str] | None = None,
    _http: HttpBackend = MISTRAL_HTTP,
) -> httpx.Client:
    if token_provider is None:
        token_provider = get_token_provider(api_key)
    run_as = RunAs(run_as)
    client_headers = _resolve_client_headers(headers, run_as, _http)
    return _http.Client(
        timeout=timeout if timeout is not None else config.http.timeout,
        headers=client_headers.client,
        follow_redirects=True,
        event_hooks=_get_hooks(
            is_async=False,
            server_url=server_url,
            token_provider=token_provider,
            run_as=run_as,
            executor_credentials_server_url=executor_credentials_server_url,
            executor_credentials_headers=executor_credentials_headers,
            deployment_headers=client_headers.deployment,
        ),
        **http_transport.sync_client_options(_http),
    )


def _get_async_client(
    timeout: float | None = None,
    *,
    run_as: RunAs,
    token_provider: TokenProvider | None = None,
    headers: httpx.Headers | dict[str, str] | None = None,
    server_url: str | None = None,
    api_key: str | None = None,
    executor_credentials_server_url: str | None = None,
    executor_credentials_headers: dict[str, str] | None = None,
    _http: HttpBackend = MISTRAL_HTTP,
) -> httpx.AsyncClient:
    if token_provider is None:
        token_provider = get_token_provider(api_key)
    run_as = RunAs(run_as)
    client_headers = _resolve_client_headers(headers, run_as, _http)
    return _http.AsyncClient(
        timeout=timeout if timeout is not None else config.http.timeout,
        headers=client_headers.client,
        follow_redirects=True,
        event_hooks=_get_hooks(
            is_async=True,
            server_url=server_url,
            token_provider=token_provider,
            run_as=run_as,
            executor_credentials_server_url=executor_credentials_server_url,
            executor_credentials_headers=executor_credentials_headers,
            deployment_headers=client_headers.deployment,
        ),
        **http_transport.async_client_options(_http),
    )


def get_mistral_client(
    server_url: str | None = None,
    api_key: str | None = None,
    *,
    server: str | None = None,
    url_params: dict[str, str] | None = None,
    timeout_ms: int | None = None,
    token_provider: TokenProvider | None = None,
    run_as: RunAs = RunAs.AUTO,
    executor_credentials_server_url: str | None = None,
    executor_credentials_headers: dict[str, str] | None = None,
) -> Mistral:
    """Create a client whose identity policy is applied to each request.

    run_as=AUTO, the default, follows the running workflow's own on_behalf_of declaration
    and otherwise behaves exactly like DEPLOYMENT, which always uses the deployment's
    credentials and MISTRAL_API_HEADERS. run_as=EXECUTOR always uses the executor
    and raises when the workflow is not on_behalf_of.

    AUTO and EXECUTOR raise instead of falling back to the deployment when the workflow
    context, the OBO execution token or the identity exchange is missing. Pass DEPLOYMENT
    for requests outside a workflow execution.

    Executor token exchange defaults to the API URL and worker credentials. Set
    ``executor_credentials_server_url`` and ``executor_credentials_headers`` for an internal
    Abraxas endpoint with header authentication. These headers default to ``MISTRAL_API_HEADERS``
    and are only sent to the token-exchange endpoint, never to downstream executor API calls.
    Non-empty exchange headers replace API-key and token-provider authentication for the exchange.
    Pass ``executor_credentials_headers={}`` to use bearer authentication without worker headers.
    """
    provider = token_provider or get_token_provider(api_key)
    resolved_server_url = server_url or config.worker.server_url
    # Only the httpx client-level timeout tracks config.http.timeout. timeout_ms is left as the caller
    # passed it (None -> the SDK's longer per-request default) so config.http.timeout (default 60s)
    # does not cap long LLM completions. The LLM timeout is set via timeout_ms / agent.mistral_client_timeout_ms.
    timeout = timeout_ms / 1000 if timeout_ms is not None else config.http.timeout
    # Auth is carried per-request by the token-provider hook on the httpx client below, so the SDK's
    # own api_key is left unset.
    client = Mistral(
        api_key=None,
        server=server,
        server_url=resolved_server_url,
        url_params=url_params,
        timeout_ms=timeout_ms,
        client=_get_sync_client(
            timeout=timeout,
            token_provider=provider,
            server_url=resolved_server_url,
            run_as=run_as,
            executor_credentials_server_url=executor_credentials_server_url,
            executor_credentials_headers=executor_credentials_headers,
        ),
        async_client=_get_async_client(
            timeout=timeout,
            token_provider=provider,
            server_url=resolved_server_url,
            run_as=run_as,
            executor_credentials_server_url=executor_credentials_server_url,
            executor_credentials_headers=executor_credentials_headers,
        ),
    )
    _configure_client_telemetry(client)
    return client


def _configure_client_telemetry(client: Mistral) -> None:
    """Route Mistral SDK spans to the workflow's global OTel provider."""
    if not config.common.otel_enabled:
        return
    try:
        # Note: redaction is set to false as the SDK can't apply it to the global provider
        # so it logs a warning instead. Redaction is handled when defining the global
        # provider exporter
        configure_telemetry(client, provider="global", redaction=False)
    except Exception as exc:
        logger.warning("Failed to configure Mistral SDK telemetry", **extract_error_context(exc))


_TargetModel = TypeVar("_TargetModel", bound=BaseModel)


def translate_model(target_cls: Type[_TargetModel], source: BaseModel) -> _TargetModel:
    """Translate a protocol model into a worker_client (Speakeasy-generated) model, or vice-versa.

    A translation layer is required because the Pydantic models in `protocol/v1/` and the ones
    Speakeasy generates in `worker_client/models/` are not strictly equivalent: Speakeasy
    serialises `uuid` and `datetime` fields as `str`, while the protocol models use native Python
    types. Using `model_dump(mode="json")` normalises every field to JSON-safe primitives before
    re-validating into the target class, ensuring the two model families stay interoperable without
    manual field mapping.

    This translation layer is temporary. The long-term fix is to move `protocol/` out of
    `workflow_sdk` into `abraxas` and have `workflow_sdk` consume Speakeasy-generated models
    directly, which will eliminate the type mismatch and make this helper unnecessary.
    See WFL-468 for details.
    """
    return target_cls.model_validate(source.model_dump(mode="json"))
