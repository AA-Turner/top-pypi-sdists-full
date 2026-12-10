import asyncio
import contextlib
import os
import random
from http import HTTPStatus
from typing import Any

import structlog

from mistralai.evaluations import _http

logger = structlog.get_logger(__name__)

OBSERVABILITY_API_PREFIX = "/v1/observability"
AGENTS_API_PREFIX = "/v2/agents"

_MAX_RETRIES = 3
_BACKOFF_BASE_SECONDS = 1.0
_BACKOFF_JITTER_MAX_SECONDS = 1.0

# Minimum per-request timeout for observability calls. The shared Mistral client defaults
# to 5s, which is too short when the backend holds a response behind a per-run lock:
# the SDK gives up while the server still commits. A longer timeout set on the Mistral
# client still wins.
_REQUEST_TIMEOUT_SECONDS = 60.0

_RATE_LIMIT_STATUS_CODE = 429
_SERVER_ERROR_STATUS_CODES = {500, 502, 503, 504}
_RETRYABLE_STATUS_CODES = {_RATE_LIMIT_STATUS_CODE} | _SERVER_ERROR_STATUS_CODES

_DEFAULT_CONSOLE_URL = "https://console.mistral.ai"
# AI Studio has no regional console: the public regional APIs link to the default one.
_REGIONAL_API_SERVERS = {"https://api.eu.mistral.ai", "https://api.us.mistral.ai"}
# The local dev stack serves its console on the `dashboard` host, not `console`.
_LOCAL_API_HOST = "https://api.mistralcdn.net"
_LOCAL_CONSOLE_HOST = "https://dashboard.mistralcdn.net"


_MAX_ERROR_TEXT_CHARS = 200
_MAX_SUMMARY_ENTRIES = 3


class ObservabilityAPIError(Exception):
    """An API call failed.

    `details` lists the validation errors reported by the server as
    `{"loc": [...], "msg": "..."}` entries, without the offending input values.
    It is empty when the server reported none.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.details: list[dict[str, Any]] = details or []


class ObservabilityUnknownOutcomeError(ObservabilityAPIError):
    """A POST sent without server-error retries was answered with a 5xx.

    The server may or may not have applied the request, so the caller cannot
    tell whether re-sending it would duplicate the write.
    """


def _truncate(text: str) -> str:
    if len(text) <= _MAX_ERROR_TEXT_CHARS:
        return text
    return text[:_MAX_ERROR_TEXT_CHARS] + "..."


def _sanitize_error_item(item: Any) -> dict[str, Any] | None:
    """Keep only `loc` and `msg` of a validation error: `input` can hold the whole oversized value."""
    if not isinstance(item, dict) or not isinstance(item.get("msg"), str):
        return None
    loc = item.get("loc")
    parts = list(loc) if isinstance(loc, list) else []
    if parts and parts[0] == "body":
        parts = parts[1:]
    return {
        "loc": [part if isinstance(part, int) else _truncate(str(part)) for part in parts],
        "msg": _truncate(item["msg"].removeprefix("Value error, ")),
    }


def _validation_details(body: Any) -> list[dict[str, Any]]:
    """Validation errors of an error body: the backend puts them in `raw_error`, FastAPI in `detail`."""
    if not isinstance(body, dict):
        return []
    for candidate in (body.get("raw_error"), body.get("detail")):
        if not isinstance(candidate, list):
            continue
        details = [entry for item in candidate if (entry := _sanitize_error_item(item))]
        if details:
            return details
    return []


def _format_detail(detail: dict[str, Any]) -> str:
    msg = str(detail["msg"])
    if not detail["loc"]:
        return msg
    return ".".join(map(str, detail["loc"])) + ": " + msg


def _error_summary(body: Any, details: list[dict[str, Any]]) -> str:
    if details:
        shown = [_format_detail(d) for d in details]
        summary = "; ".join(shown[:_MAX_SUMMARY_ENTRIES])
        if len(shown) > _MAX_SUMMARY_ENTRIES:
            summary += f" (+{len(shown) - _MAX_SUMMARY_ENTRIES} more)"
        return summary
    if not isinstance(body, dict):
        return ""
    detail = body.get("detail")
    if isinstance(detail, dict):
        detail = detail.get("message")
    if isinstance(detail, str) and detail.strip():
        return _truncate(detail.strip())
    return ""


# AI Studio refuses a non-Enterprise organization with a 403 whose message says so.
_ENTERPRISE_REQUIRED_SERVER_TEXT = "only to Enterprise organizations"
_ENTERPRISE_REQUIRED_MESSAGE = (
    "Studio evaluations require an Enterprise organization. "
    "Contact sales to upgrade: https://mistral.ai/contact. "
    "To evaluate without Studio, run with local=True."
)

_FORBIDDEN_MESSAGE = (
    "Access denied: the caller (user or service account) lacks permission for this operation in the workspace "
    "(offline evaluations, datasets or judges). On a managed workflow deployment, run the workflow with "
    "on_behalf_of=True, or grant the deployment's service account the offline_evaluations_manager role "
    "(requested_roles in the deployment API, service_account_roles in the Mistral MCP)."
)


def _is_enterprise_required(body: Any) -> bool:
    """Whether a 403 refuses a non-Enterprise organization, rather than a permission of the caller."""
    if not isinstance(body, dict):
        return False
    detail = body.get("detail")
    if isinstance(detail, dict):
        detail = detail.get("message")
    return isinstance(detail, str) and _ENTERPRISE_REQUIRED_SERVER_TEXT in detail


def _raise_api_error(response: _http.Response, error_cls: type[ObservabilityAPIError] = ObservabilityAPIError) -> None:
    body: Any = None
    with contextlib.suppress(Exception):
        body = response.json()

    error_code = None
    if isinstance(body, dict) and isinstance(body.get("detail"), dict):
        error_code = body["detail"].get("error_code")
    details = _validation_details(body)

    logger.debug(
        "API error response",
        request=f"{response.request.method} {response.request.url}",
        status_code=response.status_code,
        error_code=error_code,
        body_length=len(response.text),
        details=details,
    )

    if response.status_code == 403 and _is_enterprise_required(body):
        raise error_cls(
            _ENTERPRISE_REQUIRED_MESSAGE, status_code=response.status_code, error_code=error_code, details=details
        )

    if response.status_code == 403:
        error_message = _FORBIDDEN_MESSAGE
        summary = _error_summary(body, details)
        if summary:
            error_message += f" Server detail: {summary}"
        raise error_cls(error_message, status_code=response.status_code, error_code=error_code, details=details)

    if error_code == "PROJECT_NOT_FOUND":
        error_message = "Project not found"
        raise error_cls(error_message, status_code=response.status_code, error_code=error_code, details=details)

    error_message = f"API request failed with status {response.status_code}"
    if error_code:
        error_message += f" ({error_code})"
    summary = _error_summary(body, details)
    if summary:
        error_message += f": {summary}"
    if issubclass(error_cls, ObservabilityUnknownOutcomeError):
        error_message += "; the request may or may not have been applied"
    raise error_cls(error_message, status_code=response.status_code, error_code=error_code, details=details)


def _request_timeout_for(client: Any) -> float:
    """The observability request timeout: 60s, or the Mistral client's timeout if longer."""
    timeout_ms: int | None = getattr(client.sdk_configuration, "timeout_ms", None)
    if not timeout_ms:
        return _REQUEST_TIMEOUT_SECONDS
    return max(_REQUEST_TIMEOUT_SECONDS, timeout_ms / 1000)


def _compute_retry_delay(attempt: int) -> float:
    delay: float = _BACKOFF_BASE_SECONDS * (2 ** (attempt - 1))
    jitter: float = random.uniform(0, _BACKOFF_JITTER_MAX_SECONDS)
    return delay + jitter


# Request hooks of the Mistral Workflows SDK that set the Authorization header: the worker's token provider
# (service-account token or API key) and the executing user's credentials. Matched by class name because this
# SDK does not depend on the workflows SDK; the plugin's credential tests use the real hooks.
_AUTHORIZATION_HOOK_CLASS_NAMES = frozenset({"TokenProviderHook", "AsyncTokenProviderHook", "ExecutorCredentialsHook"})


def _sets_authorization(hook: Any) -> bool:
    return any(cls.__name__ in _AUTHORIZATION_HOOK_CLASS_NAMES for cls in type(hook).__mro__)


def _authenticates_requests(http_client: Any) -> bool:
    """Whether the HTTP client carries a request hook that sets the Authorization header.

    A key-less client (for example the workflows SDK's, which sets the service-account token on each
    request) authenticates through httpx event hooks. They run on every request sent through the client,
    including the observability calls made by ``_ObservabilityAPI``, so such a client needs no API key here.
    Other hooks (metadata, guards) do not count: a client carrying only those has no credential.
    """
    event_hooks = getattr(http_client, "event_hooks", None)
    if not isinstance(event_hooks, dict):
        return False
    return any(_sets_authorization(hook) for hook in event_hooks.get("request", []))


class _ObservabilityAPI:
    def __init__(
        self,
        base_url: str,
        api_key: str | None,
        http_client: _http.AsyncClient | None,
        console_url: str | None = None,
        request_timeout: float = _REQUEST_TIMEOUT_SECONDS,
    ) -> None:
        self._base_url = base_url.rstrip("/") + OBSERVABILITY_API_PREFIX
        self._server_url = base_url
        self._api_key = api_key
        # The Agents API of the same server, where the workspace's managed agents live.
        self.agents_api_url = base_url.rstrip("/") + AGENTS_API_PREFIX
        self._http_client = http_client
        self._console_url = console_url
        self._request_timeout = request_timeout

    @property
    def api_key(self) -> str | None:
        """The API key, or None when the client authenticates through a request hook instead."""
        return self._api_key

    @property
    def http_client(self) -> _http.AsyncClient | None:
        """The client's HTTP client, with its credentials when a request hook sets them."""
        return self._http_client

    @property
    def console_base_url(self) -> str | None:
        """Return the AI Studio console base URL used to build run links.

        Resolution order:

        1. An explicit ``console_url`` override on the client, for deployments
           whose console host does not follow the convention below.
        2. Otherwise, derived by mirroring the ``api`` subdomain of the API
           server onto ``console`` (for example, ``https://api.mistral.ai`` →
           ``https://console.mistral.ai``). The regional servers (``api.eu`` / ``api.us``)
           map to ``https://console.mistral.ai``. The local dev stack
           (``https://api.mistralcdn.net[:port]``) maps to
           ``https://dashboard.mistralcdn.net[:port]``.
        3. ``None`` when there is no override and the server URL is not served
           from an ``https://api.`` host — so no misleading link is emitted.
        """
        if self._console_url:
            return self._console_url.rstrip("/")
        server = self._server_url.rstrip("/")
        if server in _REGIONAL_API_SERVERS:
            return _DEFAULT_CONSOLE_URL
        if server == _LOCAL_API_HOST or server.startswith(_LOCAL_API_HOST + ":"):
            return _LOCAL_CONSOLE_HOST + server[len(_LOCAL_API_HOST) :]
        prefix = "https://api."
        if not server.startswith(prefix):
            return None
        return "https://console." + server[len(prefix) :]

    @classmethod
    def from_client(cls, client: Any) -> "_ObservabilityAPI":
        server_url, _ = client.sdk_configuration.get_server_details()
        security = client.sdk_configuration.security
        if callable(security):
            security = security()
        # Mirror mistralai's get_security_from_env helper (module
        # mistralai.client.utils.security): prefer the key configured on the
        # client, otherwise fall back to the MISTRAL_API_KEY env var (mistralai
        # resolves it lazily per request, so the client may carry no key itself).
        api_key = security.api_key if security is not None else os.environ.get("MISTRAL_API_KEY")

        # Reuse the async HTTP client from the Mistral SDK, inheriting its
        # configuration (SSL, proxies, etc.) when available. Its timeout is
        # overridden per request (see _request_timeout_for).
        async_client = client.sdk_configuration.async_client

        if not api_key and not _authenticates_requests(async_client):
            msg = (
                "No API key found. Pass it to the client with Mistral(api_key=...), "
                "set the MISTRAL_API_KEY environment variable, or give the client an HTTP client "
                "whose request hook sets the Authorization header (for example a service-account "
                "token provider)."
            )
            raise ValueError(msg)

        # Optional console URL override set on the client, for deployments whose
        # console host doesn't follow the api.->console. convention (see
        # console_base_url).
        console_url = getattr(client, "_console_url", None)

        return cls(
            base_url=server_url,
            api_key=api_key or None,
            http_client=async_client,
            console_url=console_url,
            request_timeout=_request_timeout_for(client),
        )

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        # Without a key the Authorization header is left to the HTTP client's request hooks.
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    async def get(self, path: str) -> dict[str, Any]:
        if self._http_client is None:
            async with _http.new_async_client() as http_client:
                return await self._get(http_client, path)
        return await self._get(self._http_client, path)

    async def _get(self, http_client: _http.AsyncClient, path: str) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        response = await self._request_with_retry(http_client, "GET", url, retry_on_network_error=True)
        result: dict[str, Any] = response.json()
        return result

    async def post(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        retry_on_server_error: bool = True,
        retry_on_network_error: bool = False,
    ) -> dict[str, Any]:
        """Send a POST request.

        Pass ``retry_on_server_error=False`` for writes the caller re-sends itself:
        a server error then raises ObservabilityUnknownOutcomeError instead of being
        retried blindly. Pass ``retry_on_network_error=True`` only for idempotent writes,
        which a resend after a lost response cannot duplicate.
        """
        _, data = await self._execute_post(
            path,
            payload,
            retry_on_server_error=retry_on_server_error,
            retry_on_network_error=retry_on_network_error,
        )
        return data

    async def post_with_status(self, path: str, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        return await self._execute_post(path, payload)

    async def _execute_post(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        retry_on_server_error: bool = True,
        retry_on_network_error: bool = False,
    ) -> tuple[int, dict[str, Any]]:
        retries = {"retry_on_server_error": retry_on_server_error, "retry_on_network_error": retry_on_network_error}
        if self._http_client is None:
            async with _http.new_async_client() as http_client:
                return await self._post(http_client, path, payload, **retries)
        return await self._post(self._http_client, path, payload, **retries)

    async def patch(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._http_client is None:
            async with _http.new_async_client() as http_client:
                return await self._patch(http_client, path, payload)
        return await self._patch(self._http_client, path, payload)

    async def _post(
        self,
        http_client: _http.AsyncClient,
        path: str,
        payload: dict[str, Any],
        *,
        retry_on_server_error: bool = True,
        retry_on_network_error: bool = False,
    ) -> tuple[int, dict[str, Any]]:
        url = f"{self._base_url}{path}"
        # Most POST endpoints are not idempotent: if the request succeeded server-side
        # but the response was lost (e.g. ReadTimeout), retrying would create
        # duplicates, so network errors are only retried for idempotent writes. A server error can also
        # come after the write committed (e.g. a gateway 504): callers that re-send
        # the write themselves opt out of its retries and get
        # ObservabilityUnknownOutcomeError instead.
        response = await self._request_with_retry(
            http_client,
            "POST",
            url,
            retry_on_network_error=retry_on_network_error,
            retry_on_server_error=retry_on_server_error,
            json=payload,
        )
        return response.status_code, response.json()

    async def _patch(self, http_client: _http.AsyncClient, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        response = await self._request_with_retry(http_client, "PATCH", url, retry_on_network_error=False, json=payload)
        result: dict[str, Any] = response.json()
        return result

    async def delete(self, path: str) -> None:
        if self._http_client is None:
            async with _http.new_async_client() as http_client:
                await self._delete(http_client, path)
                return
        await self._delete(self._http_client, path)

    async def _delete(self, http_client: _http.AsyncClient, path: str) -> None:
        url = f"{self._base_url}{path}"
        # A delete whose response was lost would 404 when re-sent: surface the network error instead.
        await self._request_with_retry(http_client, "DELETE", url, retry_on_network_error=False)

    async def _request_with_retry(
        self,
        http_client: _http.AsyncClient,
        method: str,
        url: str,
        *,
        retry_on_network_error: bool,
        retry_on_server_error: bool = True,
        **kwargs: Any,
    ) -> _http.Response:
        for attempt in range(1, _MAX_RETRIES + 2):
            try:
                response = await http_client.request(
                    method, url, headers=self._headers(), timeout=self._request_timeout, **kwargs
                )
            except _http.RETRYABLE_ERRORS as exc:
                if retry_on_network_error and attempt <= _MAX_RETRIES:
                    delay = _compute_retry_delay(attempt)
                    logger.warning(
                        "Request failed, retrying",
                        method=method,
                        url=url,
                        attempt=attempt,
                        max_retries=_MAX_RETRIES,
                        delay_seconds=round(delay, 2),
                        error=str(exc),
                    )
                    await asyncio.sleep(delay)
                    continue
                raise

            if not retry_on_server_error and response.status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
                _raise_api_error(response, ObservabilityUnknownOutcomeError)

            if response.status_code in _RETRYABLE_STATUS_CODES:
                if attempt <= _MAX_RETRIES:
                    delay = _compute_retry_delay(attempt)
                    logger.warning(
                        "Request failed, retrying",
                        method=method,
                        url=url,
                        attempt=attempt,
                        max_retries=_MAX_RETRIES,
                        delay_seconds=round(delay, 2),
                        status_code=response.status_code,
                    )
                    await asyncio.sleep(delay)
                    continue
                _raise_api_error(response)

            if response.status_code >= 400:
                _raise_api_error(response)

            return response

        # Unreachable: the last iteration always returns or raises above.
        msg = "Unexpected end of retry loop"
        raise RuntimeError(msg)
