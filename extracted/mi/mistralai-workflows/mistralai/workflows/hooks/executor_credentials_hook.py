from __future__ import annotations

import abc
import base64
import json
import threading
import time
from collections.abc import Awaitable, Callable, Mapping
from functools import cached_property
from http.cookiejar import CookieJar, DefaultCookiePolicy
from typing import OrderedDict

import httpx

from mistralai.workflows._version import USER_AGENT
from mistralai.workflows.core import _http_transport as http_transport
from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.auth import RunAs, TokenProvider
from mistralai.workflows.core.auth.header_files import get_deployment_headers, get_header_files
from mistralai.workflows.core.temporal.context_handler_interceptor import retrieve_context
from mistralai.workflows.exceptions import WorkflowError
from mistralai.workflows.hooks.header_files_hook import AsyncRefreshHeaderFilesHook, RefreshHeaderFilesHook
from mistralai.workflows.hooks.token_provider_hook import (
    AsyncTokenProviderHook,
    TokenProviderHook,
)
from mistralai.workflows.worker_client.errors import SDKError
from mistralai.workflows.worker_client.sdk import PrivateWorkerClient

logger = get_logger(__name__)

_MISSING_USER_DETAIL = "missing user_id or organization_id"

AsyncExecutorTokenSource = Callable[[str], Awaitable[str]]
"""Return the executor JWT for a run, given its execution token.

Raise ``WorkflowError(non_retryable=True)`` for a permanent refusal; any other exception is retried.
"""


def _refuse_cookies() -> CookieJar:
    # The exchange client serves every execution: a cookie set in one exchange's answer must not go out with another.
    return CookieJar(policy=DefaultCookiePolicy(allowed_domains=()))


class ExecutorCredentialsHook(abc.ABC):
    """Authenticate requests per ``run_as``, which defaults to EXECUTOR.

    AUTO follows the current workflow; DEPLOYMENT uses the worker's credentials.
    Executor JWTs are cached separately for each execution.

    By default the executor JWT comes from the Workflows API. On the async hook, an optional
    ``token_source`` replaces that exchange: it receives the execution token and returns the JWT, so
    ``server_url``, ``token_provider`` and ``headers`` are not needed to get one.
    Requests made as the deployment are unaffected.
    """

    _REFRESH_MARGIN_SECONDS = 30
    _JWT_CACHE_SIZE = 100

    def __init__(
        self,
        server_url: str,
        *,
        token_provider: TokenProvider | None = None,
        run_as: RunAs | None = None,
        headers: dict[str, str] | None = None,
        deployment_headers: Mapping[str, str] | None = None,
        token_source: AsyncExecutorTokenSource | None = None,
    ) -> None:
        self._run_as = RunAs(run_as) if run_as is not None else RunAs.EXECUTOR
        self._server_url = server_url.rstrip("/")
        self._exchange_headers = dict(headers if headers is not None else get_deployment_headers())
        self._deployment_headers = dict(deployment_headers or {})
        self._token_provider = token_provider
        self._token_source = token_source
        if (
            self._run_as == RunAs.EXECUTOR
            and self._token_source is None
            and self._token_provider is None
            and not self._exchange_headers
        ):
            raise WorkflowError(
                "Executor identity requires a token_provider or authentication headers",
                non_retryable=True,
            )
        # execution_token -> (jwt, expiration_timestamp)
        self._jwt_cache: OrderedDict[str, tuple[str, float]] = OrderedDict()

    def _cached_jwt(self, execution_token: str) -> str | None:
        if not self._is_jwt_cached_for(execution_token):
            return None
        return self._jwt_cache[execution_token][0]

    def _uses_executor_credentials(self) -> bool:
        if self._run_as == RunAs.AUTO:
            context = retrieve_context()
            if context is None:
                raise WorkflowError(
                    "run_as=AUTO requires a workflow context (AUTO is get_mistral_client()'s default); "
                    "pass run_as=RunAs.DEPLOYMENT for requests outside a workflow execution",
                    non_retryable=True,
                )
            use_executor = bool(context.on_behalf_of)
            logger.debug(
                "Resolved AUTO authentication identity",
                execution_id=context.execution_id,
                identity="executor" if use_executor else "deployment",
            )
            return use_executor
        return self._run_as == RunAs.EXECUTOR

    def _authenticate_deployment(self, request: httpx.Request) -> None:
        for name, value in self._deployment_headers.items():
            request.headers.setdefault(name, value)
        if self._token_provider is not None:
            request.headers["Authorization"] = f"Bearer {self._token_provider.get_token()}"

    def _require_executor_provider(self) -> TokenProvider | None:
        if not self._server_url or (self._token_provider is None and not self._exchange_headers):
            raise WorkflowError(
                "Executor identity requires server_url and a token_provider or authentication headers",
                non_retryable=True,
            )
        return None if self._exchange_headers else self._token_provider

    def _raise_if_non_retryable(self, exc: SDKError) -> None:
        if 300 <= exc.status_code < 400:
            location = exc.headers.get("Location")
            target = f" to {location}" if location else ""
            raise WorkflowError(
                f"Executor credentials exchange returned a redirect ({exc.status_code}){target} "
                f"for {self._server_url}; the exchange does not follow redirects, "
                "check executor_credentials_server_url points at the https endpoint",
                non_retryable=True,
            ) from exc
        if exc.status_code == 404:
            url_hint = "" if '"detail"' in exc.body else "; check executor_credentials_server_url"
            raise WorkflowError(
                f"Executor credentials exchange returned 404 for {self._server_url}: {exc.body}{url_hint}",
                non_retryable=True,
            ) from exc
        if exc.status_code == 400 and _MISSING_USER_DETAIL in exc.body:
            raise WorkflowError(
                "This workflow runs on behalf of a user, but this run has no user identity. "
                "This can happen when a parent without a user, such as a scheduled workflow, starts it.",
                non_retryable=True,
            ) from exc
        if exc.status_code in (400, 403):
            raise WorkflowError(str(exc), non_retryable=True) from exc

    @staticmethod
    def _decode_jwt_exp(token: str) -> float:
        try:
            payload_segment = token.split(".")[1]
            padded = payload_segment + "=" * (-len(payload_segment) % 4)
            payload = json.loads(base64.urlsafe_b64decode(padded))
            return float(payload["exp"])
        except (IndexError, KeyError, TypeError, ValueError) as exc:
            raise WorkflowError(
                "Executor identity token is not a JWT with an 'exp' claim",
                non_retryable=True,
            ) from exc

    def _is_jwt_cached_for(self, execution_token: str) -> bool:
        jwt_with_exp = self._jwt_cache.get(execution_token)
        if not jwt_with_exp:
            return False
        _, exp = jwt_with_exp
        if (exp - time.time()) >= self._REFRESH_MARGIN_SECONDS:
            return True
        del self._jwt_cache[execution_token]
        return False

    @staticmethod
    def _resolve_execution_token() -> str:
        context = retrieve_context()
        if not context or not context.execution_token:
            raise WorkflowError(
                "Executor identity requires a workflow context with an execution_token; "
                "ensure the call is made from within an activity or workflow execution",
                non_retryable=True,
            )
        if not context.on_behalf_of:
            raise WorkflowError(
                "Executor identity requires on_behalf_of=True on the @workflow.define decorator",
                non_retryable=True,
            )
        return context.execution_token

    @property
    def _client_headers(self) -> dict[str, str]:
        return {
            **self._exchange_headers,
            "User-Agent": USER_AGENT,
        }

    @staticmethod
    def _exchange_request_hooks(
        provider: TokenProvider | None,
        token_hook: type[TokenProviderHook] | type[AsyncTokenProviderHook],
        refresh_hook: type[RefreshHeaderFilesHook] | type[AsyncRefreshHeaderFilesHook],
    ) -> list:
        hooks: list = [token_hook(provider)] if provider else []
        header_files = get_header_files()
        if header_files is not None:
            hooks.append(refresh_hook(header_files))
        return hooks

    def _cache_jwt(self, jwt: str, execution_token: str) -> str:
        if len(self._jwt_cache) >= self._JWT_CACHE_SIZE:
            self._jwt_cache.popitem(last=False)  # FIFO eviction: drop oldest entry
        jwt_expiration_timestamp = self._decode_jwt_exp(jwt)
        self._jwt_cache[execution_token] = (jwt, jwt_expiration_timestamp)
        logger.debug(
            "identity JWT fetched and cached",
            expires_in=f"{jwt_expiration_timestamp - time.time():.2f}s",
            expires_at=jwt_expiration_timestamp,
        )
        return jwt


class AsyncExecutorCredentialsHook(ExecutorCredentialsHook):
    """Async httpx event hook for executor credential injection."""

    @cached_property
    def _worker_client(self) -> PrivateWorkerClient:
        provider = self._require_executor_provider()
        return PrivateWorkerClient(
            server_url=self._server_url,
            async_client=httpx.AsyncClient(
                headers=self._client_headers,
                cookies=_refuse_cookies(),
                event_hooks={
                    "request": self._exchange_request_hooks(
                        provider, AsyncTokenProviderHook, AsyncRefreshHeaderFilesHook
                    )
                },
                follow_redirects=False,
                **http_transport.async_client_options(),
            ),
        )

    async def _fetch_jwt(self) -> str:
        execution_token = self._resolve_execution_token()
        if (jwt := self._cached_jwt(execution_token)) is not None:
            return jwt

        if self._token_source is not None:
            return self._cache_source_jwt(await self._token_source(execution_token), execution_token)

        try:
            response = await self._worker_client.executor_identity_token_async(execution_token=execution_token)
        except SDKError as exc:
            self._raise_if_non_retryable(exc)
            raise
        return self._cache_jwt(response.token, execution_token)

    def _cache_source_jwt(self, jwt: object, execution_token: str) -> str:
        if not isinstance(jwt, str):
            raise WorkflowError(
                f"token_source returned {type(jwt).__name__}, not a JWT with an 'exp' claim",
                non_retryable=True,
            )
        try:
            return self._cache_jwt(jwt, execution_token)
        except WorkflowError as exc:
            raise WorkflowError(
                "token_source returned a string that is not a JWT with an 'exp' claim",
                non_retryable=True,
            ) from exc

    async def __call__(self, request: httpx.Request) -> None:
        if not self._uses_executor_credentials():
            self._authenticate_deployment(request)
            return
        jwt = await self._fetch_jwt()
        request.headers["Authorization"] = f"Bearer {jwt}"


class SyncExecutorCredentialsHook(ExecutorCredentialsHook):
    """Sync httpx event hook for executor credential injection."""

    def __init__(
        self,
        server_url: str,
        *,
        token_provider: TokenProvider | None = None,
        run_as: RunAs | None = None,
        headers: dict[str, str] | None = None,
        deployment_headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(
            server_url,
            token_provider=token_provider,
            run_as=run_as,
            headers=headers,
            deployment_headers=deployment_headers,
        )
        self._request_lock = threading.Lock()

    @cached_property
    def _worker_client(self) -> PrivateWorkerClient:
        provider = self._require_executor_provider()
        return PrivateWorkerClient(
            server_url=self._server_url,
            client=httpx.Client(
                headers=self._client_headers,
                cookies=_refuse_cookies(),
                event_hooks={
                    "request": self._exchange_request_hooks(provider, TokenProviderHook, RefreshHeaderFilesHook)
                },
                follow_redirects=False,
                **http_transport.sync_client_options(),
            ),
        )

    def _fetch_jwt(self) -> str:
        execution_token = self._resolve_execution_token()
        if (jwt := self._cached_jwt(execution_token)) is not None:
            return jwt

        try:
            response = self._worker_client.executor_identity_token(execution_token=execution_token)
        except SDKError as exc:
            self._raise_if_non_retryable(exc)
            raise
        return self._cache_jwt(response.token, execution_token)

    def __call__(self, request: httpx.Request) -> None:
        if not self._uses_executor_credentials():
            self._authenticate_deployment(request)
            return
        with self._request_lock:
            jwt = self._fetch_jwt()
        request.headers["Authorization"] = f"Bearer {jwt}"
