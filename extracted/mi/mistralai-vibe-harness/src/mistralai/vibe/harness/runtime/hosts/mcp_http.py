"""Streamable HTTP MCP effects shared by complete Harness hosts.

`StreamableHttpMcpClient` accepts transient endpoint access and returns Runtime
MCP catalogs and results. Raw MCP SDK models do not cross this adapter.
"""

import json
import math
import random
import re
from asyncio import sleep as _sleep
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, nullcontext
from dataclasses import dataclass, field
from http import HTTPStatus
from time import monotonic as _monotonic
from typing import TYPE_CHECKING, Annotated, Any, Literal, Protocol, cast
from urllib.parse import urlsplit

from pydantic import AnyHttpUrl, Field, JsonValue, TypeAdapter, field_validator

from .._mcp_before_call import BeforeCallStep, before_call_note
from ..capabilities.mcp_credentials import HeaderCredentialProblem, read_header_credential
from ..capabilities.models import (
    McpHttpSourceConfiguration,
    McpSourceConfiguration,
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCatalog,
)
from ..capabilities.plugins.mcp import (
    McpAnswerRefusedError,
    McpCapabilityHost,
    McpCredentialRejectedError,
    McpCredentialUnavailableError,
    McpOAuthRequiredError,
    McpRequestTimeoutError,
    McpServerUnreachableError,
    McpSourceUnavailableError,
    McpToolCallRequest,
)
from ..http import (
    checked_egress_proxy_url,
    egress_proxy_transport,
    env_proxy_transport,
    parse_retry_after,
    shown_origin,
)
from ..http_pool import HttpTransportPool
from ..logging import bound_log_ids, get_logger
from ..model import RuntimeModel
from .mcp import (
    _DEFAULT_CAP,
    MCP_ERROR_NAMES,
    MCP_HTTP,
    AnswerRefusedPhase,
    McpClientInfo,
    McpReadResourceResult,
    _resolve_max_answer_bytes,
    answer_refusal,
    build_mcp_read_resource_request,
    build_mcp_read_resource_result,
    build_mcp_remote_tool_definition,
    build_mcp_tool_call_result,
    capped_mcp_stream_options,
    mcp_timeout,
    mcp_types,
    record_answer_refused,
    refusal_reason,
    refused_call_message,
)
from .mcp_http_credentials import (
    DEFAULT_MCP_HTTP_CREDENTIAL_POLICY,
    McpHttpCredentialPolicy,
    McpHttpCredentialProvider,
    run_with_credentials,
)

if TYPE_CHECKING:
    from .mcp_client import McpClientSession

logger = get_logger(__name__)

_HTTP_URL_ADAPTER = TypeAdapter(AnyHttpUrl)
# The statuses of a server that refuses the credential a request sent, or the lack of one.
_CREDENTIAL_REFUSALS = (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN)
_RETRY_STATUSES = frozenset({502, 503, 504})
_RETRY_METHODS = frozenset(
    {"initialize", "notifications/initialized", "tools/list", "resources/read"}
)
# `WWW-Authenticate` grammar (RFC 9110 section 11.6.1): comma-separated challenges, each a scheme
# followed by a token68 or by `name=value` parameters, where a value is a token or a quoted string.
_TOKEN = r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
_QUOTED_STRING = r'"(?:[^"\\]|\\.)*"'
_AUTH_HEADER = re.compile(rf"(?:[^\",]|{_QUOTED_STRING}|,)*")
_AUTH_ELEMENT = re.compile(rf"(?:[^\",]|{_QUOTED_STRING})+")
_TOKEN68 = re.compile(r"[A-Za-z0-9\-._~+/]+=*")
_AUTH_PARAM = re.compile(rf"({_TOKEN})[ \t]*=[ \t]*(?:{_TOKEN}|{_QUOTED_STRING})")
_AUTH_CHALLENGE = re.compile(rf"({_TOKEN})(?:[ \t]+(.*))?", re.DOTALL)


@dataclass(frozen=True, slots=True)
class McpHttpRetryPolicy:
    """Operator-owned retry budget for transient HTTP 5xx during MCP pre-call steps."""

    max_retries: int = 2
    base_delay_seconds: float = 0.25
    max_delay_seconds: float = 2.0

    def __post_init__(self) -> None:
        if isinstance(self.max_retries, bool) or self.max_retries < 0:
            raise ValueError("max_retries must be >= 0")
        if not math.isfinite(self.base_delay_seconds) or self.base_delay_seconds < 0:
            raise ValueError("base_delay_seconds must be finite and >= 0")
        if (
            not math.isfinite(self.max_delay_seconds)
            or self.max_delay_seconds < self.base_delay_seconds
        ):
            raise ValueError("max_delay_seconds must be finite and >= base_delay_seconds")


DEFAULT_MCP_HTTP_RETRY_POLICY = McpHttpRetryPolicy()


@dataclass(frozen=True, slots=True)
class McpHttpTransportPolicy:
    """Operator-owned HTTP transport settings for MCP listing and responses."""

    max_list_pages: int = 1_000
    user_agent: str | None = None
    client_info: McpClientInfo | None = None
    max_answer_bytes: int | None = field(
        default_factory=lambda: _resolve_max_answer_bytes(_DEFAULT_CAP)
    )
    # Every request, redirects included, goes through this proxy, whatever the proxy
    # environment says; None routes by the environment.
    egress_proxy_url: str | None = field(default=None, repr=False)
    # Refuse an endpoint that is not https before any connection.
    require_https: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.max_list_pages, bool) or self.max_list_pages < 1:
            raise ValueError("max_list_pages must be an int >= 1")
        if self.user_agent == "":
            raise ValueError("user_agent must be a non-empty string or None")
        _resolve_max_answer_bytes(self.max_answer_bytes)
        if self.egress_proxy_url is not None:
            checked_egress_proxy_url(self.egress_proxy_url)


DEFAULT_MCP_HTTP_TRANSPORT_POLICY = McpHttpTransportPolicy()


class McpHttpEndpoint(RuntimeModel):
    """Transient MCP endpoint access resolved by a complete host."""

    url: Annotated[str, Field(min_length=1)]
    headers: Annotated[dict[str, str], Field(repr=False)] = {}

    @field_validator("url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        return str(_HTTP_URL_ADAPTER.validate_python(value))


class McpHttpListToolsRequest(RuntimeModel):
    endpoint: McpHttpEndpoint
    startup_timeout_seconds: Annotated[float, Field(gt=0)]


class McpHttpToolCallRequest(RuntimeModel):
    endpoint: McpHttpEndpoint
    tool_name: Annotated[str, Field(min_length=1)]
    arguments: dict[str, JsonValue]
    startup_timeout_seconds: Annotated[float, Field(gt=0)]
    tool_timeout_seconds: Annotated[float, Field(gt=0)]
    meta: dict[str, JsonValue] | None = None


class McpHttpReadResourceRequest(RuntimeModel):
    endpoint: McpHttpEndpoint
    uri: Annotated[str, Field(min_length=1)]
    startup_timeout_seconds: Annotated[float, Field(gt=0)]
    read_timeout_seconds: Annotated[float, Field(gt=0)]


McpHttpReadResourceResult = McpReadResourceResult


class McpHttpClient(Protocol):
    """Perform HTTP MCP effects and return Runtime-owned values."""

    async def list_tools(
        self,
        request: McpHttpListToolsRequest,
    ) -> McpToolCatalog: ...

    async def call_tool(
        self,
        request: McpHttpToolCallRequest,
    ) -> McpToolCallResult: ...


class StreamableHttpMcpClient(McpHttpClient):
    """Perform MCP operations through the SDK's Streamable HTTP transport."""

    def __init__(
        self,
        *,
        http_transport_pool: HttpTransportPool | None = None,
        retry_policy: McpHttpRetryPolicy = DEFAULT_MCP_HTTP_RETRY_POLICY,
        transport_policy: McpHttpTransportPolicy | None = None,
    ) -> None:
        self._http_transport_pool = http_transport_pool
        self._retry_policy = retry_policy
        self._transport_policy = transport_policy

    async def list_tools(
        self,
        request: McpHttpListToolsRequest,
    ) -> McpToolCatalog:
        policy = self._transport_policy or McpHttpTransportPolicy()
        try:
            async with _open_mcp_session(
                request.endpoint,
                startup_timeout_seconds=request.startup_timeout_seconds,
                read_timeout_seconds=request.startup_timeout_seconds,
                http_transport_pool=self._http_transport_pool,
                allow_retry=lambda: True,
                retry_policy=self._retry_policy,
                transport_policy=policy,
            ) as (session, initialized):
                tools = [
                    build_mcp_remote_tool_definition(tool)
                    async for page in _iter_tools_pages(
                        session, max_pages=policy.max_list_pages, strict=True
                    )
                    for tool in page.tools
                ]
                return McpToolCatalog(tools=tools, instructions=initialized.instructions)
        except McpAnswerRefusedError as error:
            # No tool ran: the catalog listing comes before any call. Its caller does not retry
            # it, since the same answer comes again.
            record_answer_refused(phase="listing", refusal=error.refusal)
            raise

    async def call_tool(
        self,
        request: McpHttpToolCallRequest,
    ) -> McpToolCallResult:
        step: _McpCallStep = "initialize"
        policy = self._transport_policy or McpHttpTransportPolicy()
        try:
            async with _open_mcp_session(
                request.endpoint,
                startup_timeout_seconds=request.startup_timeout_seconds,
                read_timeout_seconds=request.tool_timeout_seconds,
                http_transport_pool=self._http_transport_pool,
                allow_retry=lambda: step != "tools/call",
                retry_policy=self._retry_policy,
                transport_policy=policy,
            ) as (session, _initialized):
                # The MCP SDK checks a result against its tool's output schema, and lists the
                # tools to learn the schema when this session has not. Listing first keeps that
                # request before the call: when it fails, the tool has not run and a retry is
                # safe. Listed after the call, its failure would report a tool that ran, and its
                # side effects, as failed. Outside the `try`: a listing error is named by its
                # code only.
                step = "tools/list"
                async for page in _iter_tools_pages(
                    session, max_pages=policy.max_list_pages, strict=False
                ):
                    if any(tool.name == request.tool_name for tool in getattr(page, "tools", ())):
                        break
                step = "tools/call"
                try:
                    call_kwargs: dict[str, Any] = {
                        "read_timeout_seconds": mcp_timeout(request.tool_timeout_seconds)
                    }
                    if request.meta:
                        call_kwargs["meta"] = dict(request.meta)
                    result = await session.call_tool(
                        request.tool_name,
                        cast(dict[str, object], request.arguments),
                        **call_kwargs,
                    )
                except Exception as error:
                    rejected = _tool_call_rejection(error, max_answer_bytes=policy.max_answer_bytes)
                    if rejected is None:
                        raise
                    raise rejected from error
                return build_mcp_tool_call_result(mcp_types.CallToolResult.model_validate(result))
        except McpAnswerRefusedError as error:
            return _refused_answer_failure(
                error, request, step, max_answer_bytes=policy.max_answer_bytes
            )
        except McpSourceUnavailableError as error:
            # `_open_mcp_session` raises every error of this client as `McpSourceUnavailableError`.
            raise _at_step(error, step) from error.__cause__

    async def read_resource(
        self,
        request: McpHttpReadResourceRequest,
    ) -> McpHttpReadResourceResult:
        phase: AnswerRefusedPhase = "listing"
        policy = self._transport_policy or McpHttpTransportPolicy()
        try:
            async with _open_mcp_session(
                request.endpoint,
                startup_timeout_seconds=request.startup_timeout_seconds,
                read_timeout_seconds=request.read_timeout_seconds,
                http_transport_pool=self._http_transport_pool,
                allow_retry=lambda: True,
                retry_policy=self._retry_policy,
                transport_policy=policy,
            ) as (session, _initialized):
                phase = "call"
                result = await session.send_request(
                    build_mcp_read_resource_request(request.uri),
                    mcp_types.ReadResourceResult,
                    request_read_timeout_seconds=mcp_timeout(request.read_timeout_seconds),
                )
                return build_mcp_read_resource_result(result)
        except McpAnswerRefusedError as error:
            record_answer_refused(phase=phase, refusal=error.refusal)
            raise


async def _iter_tools_pages(
    session: "McpClientSession", *, max_pages: int, strict: bool
) -> AsyncIterator[mcp_types.ListToolsResult]:
    cursor: str | None = None
    seen_cursors: set[str] = set()
    for _ in range(max_pages):
        page = (
            await session.list_tools()
            if cursor is None
            else await session.list_tools(params=mcp_types.PaginatedRequestParams(cursor=cursor))
        )
        yield page
        next_cursor = getattr(page, "next_cursor", None) or getattr(page, "nextCursor", None)
        if not isinstance(next_cursor, str) or not next_cursor:
            return
        if next_cursor in seen_cursors:
            if strict:
                raise McpSourceUnavailableError("MCP tools/list repeated a pagination cursor")
            return
        seen_cursors.add(next_cursor)
        cursor = next_cursor
    if strict:
        raise McpSourceUnavailableError(f"MCP tools/list exceeded the {max_pages} page limit")


def _refused_answer_failure(
    error: McpAnswerRefusedError,
    request: McpHttpToolCallRequest,
    step: "_McpCallStep",
    *,
    max_answer_bytes: int | None,
) -> McpToolCallFailed:
    """The tool result of a call whose answer, or an answer before it, the cap refused.

    A result, not an error, so that no caller retries it, as an activity's retry policy would: a
    call whose answer was refused may have run the tool, and an answer before it comes again as
    it was.
    """
    calling = step == "tools/call"
    record_answer_refused(phase="call" if calling else "listing", refusal=error.refusal)
    logger.warning(
        "mcp_tool_call_failed",
        server=shown_origin(request.endpoint.url),
        tool=request.tool_name,
        step=step,
        reason=f"answer_{error.refusal}",
        # Its own text, which says why: none of it comes from the server.
        error=str(error),
    )
    if calling:
        return McpToolCallFailed(
            message=refused_call_message(error.refusal, max_answer_bytes=max_answer_bytes)
        )
    return McpToolCallFailed(message=f"{error}. {before_call_note(step, retry_cannot_help=True)}")


@asynccontextmanager
async def _open_mcp_session(
    endpoint: McpHttpEndpoint,
    *,
    startup_timeout_seconds: float,
    read_timeout_seconds: float,
    http_transport_pool: HttpTransportPool | None = None,
    allow_retry: Callable[[], bool] = lambda: False,
    retry_policy: McpHttpRetryPolicy = DEFAULT_MCP_HTTP_RETRY_POLICY,
    transport_policy: McpHttpTransportPolicy | None = None,
) -> AsyncIterator[tuple["McpClientSession", mcp_types.InitializeResult]]:
    # The MCP client loads here, when a source is first reached, not with this module.
    from . import mcp_client  # noqa: PLC0415

    policy = transport_policy or McpHttpTransportPolicy()
    if policy.require_https and urlsplit(endpoint.url).scheme != "https":
        raise McpSourceUnavailableError(
            f"MCP server {shown_origin(endpoint.url)} is refused: only https is allowed"
        )
    request_headers = dict(endpoint.headers)
    if policy.user_agent is not None and not any(
        name.lower() == "user-agent" for name in request_headers
    ):
        request_headers["User-Agent"] = policy.user_agent
    client_kwargs: dict[str, Any] = {
        # MCP SDK follows same-origin redirects (stream_within_origin) and refuses cross-origin.
        "follow_redirects": False,
        "headers": request_headers,
        "event_hooks": {"response": [_raise_for_refusal]},
        "timeout": MCP_HTTP.Timeout(
            startup_timeout_seconds,
            read=read_timeout_seconds,
        ),
    }
    session_kwargs: dict[str, object] = {
        "read_timeout_seconds": mcp_timeout(startup_timeout_seconds)
    }
    if (info := policy.client_info) is not None:
        session_kwargs["client_info"] = mcp_types.Implementation(
            name=info.name, version=info.version
        )
    try:
        base_cm = (
            _borrowed_transport(http_transport_pool, policy.egress_proxy_url)
            if http_transport_pool is not None
            else nullcontext(_unpooled_transport(policy.egress_proxy_url))
        )
        async with base_cm as base:
            transport = _PreCallRetryTransport(
                base,
                allow_retry,
                _monotonic() + startup_timeout_seconds,
                retry_policy,
                read_timeout_seconds=read_timeout_seconds,
            )
            async with (
                MCP_HTTP.AsyncClient(
                    **client_kwargs,
                    transport=transport,
                    trust_env=False,
                ) as http_client,
                # MCP 1 also yields a session-id getter; MCP 2 yields the two streams only.
                mcp_client.streamable_http_client(
                    endpoint.url,
                    **capped_mcp_stream_options(
                        http_client, max_answer_bytes=policy.max_answer_bytes
                    ),
                ) as streams,
                mcp_client.McpClientSession(streams[0], streams[1], **session_kwargs) as session,
            ):
                initialized = await session.initialize()
                yield session, initialized
    except ExceptionGroup as group:
        # The MCP SDK runs its transport in task groups, whose message names none of the
        # errors inside, so a caller reporting it would hide the failure from the model.
        raise _request_error(
            group,
            sent_credentials=bool(endpoint.headers),
            max_answer_bytes=policy.max_answer_bytes,
        ) from group


def _borrowed_transport(pool: HttpTransportPool, egress_proxy_url: str | None) -> Any:
    # Named only when set, so a pool written before the argument existed still lends.
    if egress_proxy_url is None:
        return pool.borrow_transport(pool_class="mcp", http_module=MCP_HTTP)
    return pool.borrow_transport(
        pool_class="mcp", http_module=MCP_HTTP, egress_proxy_url=egress_proxy_url
    )


def _unpooled_transport(egress_proxy_url: str | None) -> Any:
    verify = MCP_HTTP.create_ssl_context(trust_env=True)
    if egress_proxy_url is None:
        return env_proxy_transport(MCP_HTTP, verify=verify)
    return egress_proxy_transport(MCP_HTTP, proxy_url=egress_proxy_url, verify=verify)


class _PreCallRetryTransport(MCP_HTTP.AsyncBaseTransport):
    def __init__(
        self,
        transport: Any,
        allow_retry: Callable[[], bool],
        startup_deadline: float,
        retry_policy: McpHttpRetryPolicy = DEFAULT_MCP_HTTP_RETRY_POLICY,
        *,
        read_timeout_seconds: float | None = None,
    ) -> None:
        self._transport = transport
        self._allow_retry = allow_retry
        self._startup_deadline = startup_deadline
        self._retry_policy = retry_policy
        self._read_timeout_seconds = read_timeout_seconds

    async def handle_async_request(self, request: Any) -> Any:
        policy = self._retry_policy
        method = (
            (_jsonrpc_body(request) or {}).get("method")
            if policy.max_retries > 0 and self._allow_retry()
            else None
        )
        if not isinstance(method, str) or method not in _RETRY_METHODS:
            return await self._transport.handle_async_request(request)
        deadline = (
            _monotonic() + self._read_timeout_seconds
            if method == "resources/read" and self._read_timeout_seconds is not None
            else self._startup_deadline
        )
        attempt = 0
        while True:
            response = await self._transport.handle_async_request(request)
            if attempt >= policy.max_retries or response.status_code not in _RETRY_STATUSES:
                return response
            retry_after = parse_retry_after(response.headers.get("retry-after"))
            base = (
                retry_after
                if retry_after is not None
                else policy.base_delay_seconds * (2 ** min(attempt, 64))
            )
            delay = min(
                base + random.uniform(0.0, policy.base_delay_seconds), policy.max_delay_seconds
            )
            if delay >= deadline - _monotonic():
                return response
            attempt += 1
            await response.aclose()
            logger.warning(
                "mcp_http_pre_call_retry",
                server=shown_origin(str(request.url)),
                method=method,
                status_code=response.status_code,
                attempt=attempt,
                delay_seconds=round(delay, 3),
            )
            await _sleep(delay)

    async def aclose(self) -> None:
        await self._transport.aclose()


def _jsonrpc_body(request: Any) -> dict[str, Any] | None:
    if request.method != "POST":
        return None
    try:
        payload = json.loads(request.content)
    except (MCP_HTTP.RequestNotRead, ValueError, UnicodeDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


# `Any`: `MCP_HTTP` is `httpx` or `httpx2`, picked at import, so no one response type fits.
async def _raise_for_refusal(response: Any) -> None:
    # MCP 2 turns a 401 or 403 into a JSON-RPC error, which drops the status and the
    # `WWW-Authenticate` challenge that tell a rejected credential from an OAuth server. Raising
    # before the transport reads the response keeps both, as MCP 1 does with its own raise. The
    # text names the status alone: the MCP SDK logs it, and `raise_for_status()` would quote the
    # request URL, which can carry a credential, and the server's reason phrase.
    # Also raise on transient 5xx JSON-RPC requests (not notifications) so MCP 2 keeps the status.
    if (
        response.status_code in _CREDENTIAL_REFUSALS
        or _serves_no_mcp_here(response)
        or (
            response.status_code in _RETRY_STATUSES
            and (_jsonrpc_body(response.request) or {}).get("id") is not None
        )
    ):
        raise MCP_HTTP.HTTPStatusError(
            f"HTTP {response.status_code}", request=response.request, response=response
        )


def _serves_no_mcp_here(response: Any) -> bool:
    # Both MCP SDKs turn a 404 into a JSON-RPC error, as for a session the server ended. Without
    # a session id, the request named no session: the server does not serve MCP at this URL.
    return (
        response.status_code == HTTPStatus.NOT_FOUND
        and "mcp-session-id" not in response.request.headers
    )


type _McpCallStep = BeforeCallStep | Literal["tools/call"]

_STEP_ATTRIBUTE = "_mcp_call_step"


def _at_step(error: McpSourceUnavailableError, step: _McpCallStep) -> McpSourceUnavailableError:
    """Name the step a tool call failed at, and say when the tool did not run.

    The same type keeps the reason for this process's log. A Workflow keeps only the message of
    a failed call, so the step and the advice go in the text.
    """
    if step == "tools/call":
        named = error
    else:
        note = before_call_note(step, retry_cannot_help=_fails_until_the_user_acts(error))
        named = type(error)(f"{error}. {note}")
    setattr(named, _STEP_ATTRIBUTE, step)
    return named


def _fails_until_the_user_acts(error: McpSourceUnavailableError) -> bool:
    # A refused credential, OAuth sign-in included, or a URL the server does not serve.
    if isinstance(error, McpCredentialRejectedError):
        return True
    cause = error.__cause__
    return cause is not None and any(
        _status_code(leaf) == HTTPStatus.NOT_FOUND for leaf in _leaf_errors(cause)
    )


def _step_of(error: McpSourceUnavailableError) -> _McpCallStep | None:
    # None for an error no `StreamableHttpMcpClient` raised, such as a missing credential or an
    # injected client's.
    return getattr(error, _STEP_ATTRIBUTE, None)


def _rejected_for_its_arguments(error: McpSourceUnavailableError) -> bool:
    group = error.__cause__
    return isinstance(group, BaseExceptionGroup) and any(
        isinstance(leaf, _ToolCallRejectedError) and leaf.code == _INVALID_PARAMS
        for leaf in _leaf_errors(group)
    )


def _logged_error(error: McpSourceUnavailableError) -> str:
    # A `tools/call` error keeps the server's message for the model, and a server's message can
    # echo a credential: the log names it by its code only, as every other request error.
    group = error.__cause__
    if _step_of(error) != "tools/call" or not isinstance(group, BaseExceptionGroup):
        return str(error)
    return "MCP request failed: " + "; ".join(
        f"McpError {leaf.code}"
        if isinstance(leaf, _ToolCallRejectedError)
        else _describe_error(leaf)
        for leaf in _leaf_errors(group)
    )


class _ToolCallRejectedError(Exception):
    """A JSON-RPC error the server returned for `tools/call`, named with the server's message.

    Only this error keeps the server's text: the model needs it to fix its arguments, and that
    server's tool results already reach the model as they are. Errors while opening or
    initializing the session, or listing its tools before the call, stay named by code only,
    with the step that failed.
    """

    def __init__(self, code: int, message: str) -> None:
        super().__init__(f"McpError {code}: {message}")
        self.code = code


# JSON-RPC's code for invalid params, which MCP servers also return for an unknown tool.
_INVALID_PARAMS = -32602


def _tool_call_rejection(
    error: Exception, *, max_answer_bytes: int | None
) -> _ToolCallRejectedError | None:
    if type(error).__name__ not in MCP_ERROR_NAMES or isinstance(error.__context__, TimeoutError):
        return None
    data = getattr(error, "error", None)
    code = getattr(data, "code", None)
    message = getattr(data, "message", None)
    if not isinstance(code, int) or not isinstance(message, str) or not message:
        return None
    if answer_refusal(error, max_answer_bytes=max_answer_bytes) is not None:
        # Not the server's rejection: `_request_error` reads MCP's error for an SSE answer the
        # cap refused as it is.
        return None
    return _ToolCallRejectedError(code, message)


# The Host's earlier name for the error, now owned by the Runtime so a Workflow can rebuild it.
McpRequestError = McpSourceUnavailableError


class McpHttpCapabilityHost(McpCapabilityHost):
    """Execute caller-authored HTTP MCP sources without product resolution."""

    def __init__(
        self,
        client: McpHttpClient | None = None,
        *,
        http_transport_pool: HttpTransportPool | None = None,
        retry_policy: McpHttpRetryPolicy = DEFAULT_MCP_HTTP_RETRY_POLICY,
        transport_policy: McpHttpTransportPolicy | None = None,
        credentials: McpHttpCredentialProvider | None = None,
        credential_policy: McpHttpCredentialPolicy = DEFAULT_MCP_HTTP_CREDENTIAL_POLICY,
    ) -> None:
        if client is None:
            client_kwargs: dict[str, Any] = {}
            if http_transport_pool is not None:
                client_kwargs["http_transport_pool"] = http_transport_pool
            if retry_policy != DEFAULT_MCP_HTTP_RETRY_POLICY:
                client_kwargs["retry_policy"] = retry_policy
            if transport_policy is not None:
                client_kwargs["transport_policy"] = transport_policy
            client = StreamableHttpMcpClient(**client_kwargs)
        self._client = client
        self._credentials, self._credential_policy = credentials, credential_policy

    async def list_tools(
        self,
        source: McpSourceConfiguration,
    ) -> McpToolCatalog:
        http_source = _require_http_source(source)
        try:
            return await self._run(
                http_source,
                lambda ep: self._client.list_tools(
                    McpHttpListToolsRequest(
                        endpoint=ep, startup_timeout_seconds=http_source.startup_timeout_seconds
                    )
                ),
            )
        except McpSourceUnavailableError as error:
            # One warning per failed attempt, so a retried listing can log again before it works.
            # Not logged where the source is dropped: that code also runs as Workflow code, which
            # a replay would run again.
            logger.warning(
                "mcp_source_list_failed",
                source_id=http_source.id,
                source_name=http_source.name,
                # The source's id and name tell apart two sources on one server.
                server=shown_origin(http_source.url),
                reason=error.reason,
                error=str(error),
                error_type=type(error).__name__,
            )
            raise

    async def call_tool(
        self,
        request: McpToolCallRequest,
    ) -> McpToolCallResult:
        source = _require_http_source(request.source)
        try:
            # The client logs a call whose answer the cap refused, and returns it as a result:
            # these ids tell apart two sources on one server there too.
            with bound_log_ids(source_id=source.id, source_name=source.name):
                return await self._run(
                    source,
                    lambda ep: self._client.call_tool(
                        McpHttpToolCallRequest(
                            endpoint=ep,
                            tool_name=request.remote_tool_name,
                            arguments=dict(request.arguments),
                            startup_timeout_seconds=source.startup_timeout_seconds,
                            tool_timeout_seconds=source.tool_timeout_seconds,
                        )
                    ),
                )
        except McpSourceUnavailableError as error:
            # The model reads the failure in its tool result; operators see it only here, such
            # as a server that starts refusing the listing before each call. A call the server
            # rejects for its arguments is the model's to fix; any other error is the server's.
            log = logger.info if _rejected_for_its_arguments(error) else logger.warning
            log(
                "mcp_tool_call_failed",
                source_id=source.id,
                source_name=source.name,
                server=shown_origin(source.url),
                tool=request.remote_tool_name,
                step=_step_of(error),
                reason=error.reason,
                error=_logged_error(error),
                error_type=type(error).__name__,
            )
            raise

    async def read_resource(
        self,
        source: McpSourceConfiguration,
        uri: str,
        *,
        timeout_seconds: float | None = None,
    ) -> McpHttpReadResourceResult:
        http_source = _require_http_source(source)
        raw_read_resource = getattr(self._client, "read_resource", None)
        if not callable(raw_read_resource):
            raise NotImplementedError(
                f"{type(self._client).__name__} does not support reading MCP resources"
            )
        read_resource = cast(
            Callable[[McpHttpReadResourceRequest], Awaitable[McpHttpReadResourceResult]],
            raw_read_resource,
        )
        read_timeout = (
            timeout_seconds if timeout_seconds is not None else http_source.tool_timeout_seconds
        )
        try:
            with bound_log_ids(source_id=http_source.id, source_name=http_source.name):
                return await self._run(
                    http_source,
                    lambda ep: read_resource(
                        McpHttpReadResourceRequest(
                            endpoint=ep,
                            uri=uri,
                            startup_timeout_seconds=http_source.startup_timeout_seconds,
                            read_timeout_seconds=read_timeout,
                        )
                    ),
                )
        except McpSourceUnavailableError as error:
            logger.warning(
                "mcp_resource_read_failed",
                source_id=http_source.id,
                source_name=http_source.name,
                server=shown_origin(http_source.url),
                reason=error.reason,
                error=str(error),
                error_type=type(error).__name__,
            )
            raise

    async def _run[ResultT](
        self,
        source: McpHttpSourceConfiguration,
        op: Callable[[McpHttpEndpoint], Awaitable[ResultT]],
    ) -> ResultT:
        if self._credentials is None:
            return await op(_endpoint(source))
        return await run_with_credentials(
            source,
            self._credentials,
            self._credential_policy,
            lambda h: op(_endpoint(source, h)),
            _refusal_status,
        )


def _require_http_source(
    source: McpSourceConfiguration,
) -> McpHttpSourceConfiguration:
    if not isinstance(source, McpHttpSourceConfiguration):
        raise ValueError(f"HTTP MCP Host cannot resolve {source.transport!r} source {source.id!r}")
    return source


def _endpoint(
    source: McpHttpSourceConfiguration, overrides: dict[str, str] | None = None
) -> McpHttpEndpoint:
    skip = frozenset(name.lower() for name in overrides or ())
    return McpHttpEndpoint(
        url=source.url, headers=_resolved_headers(source, skip) | (overrides or {})
    )


def _refusal_status(error: McpCredentialRejectedError) -> Literal[401, 403] | None:
    if isinstance(error, McpOAuthRequiredError):
        return 401
    statuses = {_status_code(e) for e in _leaf_errors(error.__cause__)} if error.__cause__ else ()
    if HTTPStatus.UNAUTHORIZED in statuses:
        return 401
    return 403 if HTTPStatus.FORBIDDEN in statuses else None


def _resolved_headers(
    source: McpHttpSourceConfiguration, skip: frozenset[str] = frozenset()
) -> dict[str, str]:
    resolved: dict[str, str] = {}
    missing: list[str] = []
    illegal: list[str] = []
    for header, variable in source.auth_header_env_vars.items():
        if header.lower() in skip:
            continue
        match read_header_credential(variable):
            case HeaderCredentialProblem.UNSET:
                missing.append(variable)
            case HeaderCredentialProblem.ILLEGAL:
                illegal.append(variable)
            case str() as value:
                resolved[header] = value
    reasons: list[str] = []
    if missing:
        reasons.append(f"{_variables(missing)} {_plural(missing, 'is', 'are')} unset or empty here")
    if illegal:
        values = _plural(illegal, "holds a value", "hold values")
        reasons.append(f"{_variables(illegal)} {values} that cannot be sent as a header")
    if reasons:
        # Named, never quoted, and raised before the value reaches the transport: HTTPX puts an
        # illegal header value in its exception text, which a Workflow would persist in history.
        raise McpCredentialUnavailableError(f"MCP source {source.name!r}: {'; '.join(reasons)}")
    return resolved


def _variables(variables: list[str]) -> str:
    noun = _plural(variables, "environment variable", "environment variables")
    return f"{noun} {', '.join(sorted(set(variables)))}"


def _plural(variables: list[str], one: str, several: str) -> str:
    # Two headers can read the same variable, which is still one variable to set.
    return several if len(set(variables)) > 1 else one


def _request_error(
    group: ExceptionGroup[Exception],
    *,
    sent_credentials: bool,
    max_answer_bytes: int | None,
) -> McpSourceUnavailableError:
    leaves = _leaf_errors(group)
    for leaf in leaves:
        refusal = answer_refusal(leaf, max_answer_bytes=max_answer_bytes)
        if refusal is not None:
            # The rest, such as the closed stream, follows from the answer the cap refused.
            reason = refusal_reason(refusal, max_answer_bytes=max_answer_bytes)
            return McpAnswerRefusedError(f"MCP request failed: {reason}", refusal=refusal)
    for leaf in leaves:
        if isinstance(leaf, McpSourceUnavailableError):
            return leaf
    message = "MCP request failed: " + "; ".join(_describe_error(error) for error in leaves)
    if not any(_requires_oauth(error) for error in leaves):
        return _request_error_type(leaves)(message)
    if sent_credentials:
        # An MCP server names its OAuth metadata in every 401, also when it rejects a wrong or
        # expired static token, so a sent credential is reported as rejected first.
        return McpCredentialRejectedError(f"{message}; the server also accepts OAuth sign-in")
    return McpOAuthRequiredError(message)


def _request_error_type(leaves: list[BaseException]) -> type[McpSourceUnavailableError]:
    # A failed request can raise several errors at once; the most specific explains the rest.
    if any(_status_code(error) in _CREDENTIAL_REFUSALS for error in leaves):
        return McpCredentialRejectedError
    if any(isinstance(error, MCP_HTTP.ConnectError) for error in leaves):
        return McpServerUnreachableError
    if any(_is_timeout(error) for error in leaves):
        return McpRequestTimeoutError
    return McpSourceUnavailableError


def _is_timeout(error: BaseException) -> bool:
    if isinstance(error, (MCP_HTTP.TimeoutException, TimeoutError)):
        return True
    # The MCP SDK raises its own error from the TimeoutError of a wait for a response, which can
    # fire before the HTTP read timeout does.
    return isinstance(error.__context__, TimeoutError)


def _status_code(error: BaseException) -> int | None:
    if not isinstance(error, MCP_HTTP.HTTPStatusError):
        return None
    # `MCP_HTTP` is picked at import, so the type checker cannot narrow `error` here.
    return cast(Any, error).response.status_code


def _requires_oauth(error: BaseException) -> bool:
    if _status_code(error) != HTTPStatus.UNAUTHORIZED:
        return False
    # A server may split one challenge across repeated fields, which HTTP joins with commas.
    headers = cast(Any, error).response.headers.get_list("www-authenticate")
    return _names_oauth_metadata(", ".join(headers))


def _names_oauth_metadata(header: str) -> bool:
    # MCP authorization has an OAuth server name its metadata in its Bearer challenge (RFC 9728),
    # which tells it from a server that only wants a static token. Only a parameter of a Bearer
    # challenge counts, not text inside another parameter's quoted value or another scheme.
    if _AUTH_HEADER.fullmatch(header) is None:
        return False
    scheme: str | None = None
    # A challenge's parameters follow its scheme after a space, and a challenge holds a token68 or
    # parameters, never both: a parameter after a bare scheme or a token68 is malformed.
    takes_params = False
    # The whole header is checked before it counts, so malformed text after the metadata is caught.
    names_metadata = False
    for match in _AUTH_ELEMENT.finditer(header):
        element = match.group().strip(" \t")
        if not element:
            continue
        param = _AUTH_PARAM.fullmatch(element)
        if param is not None and not takes_params:
            return False
        if param is None:
            challenge = _AUTH_CHALLENGE.fullmatch(element)
            if challenge is None:
                return False
            scheme = challenge.group(1).lower()
            rest = challenge.group(2)
            param = _AUTH_PARAM.fullmatch(rest or "")
            takes_params = param is not None
            if param is None:
                if rest is not None and _TOKEN68.fullmatch(rest) is None:
                    return False
                # A bare scheme or a token68, neither of which names the metadata.
                continue
        if scheme == "bearer" and param.group(1).lower() == "resource_metadata":
            names_metadata = True
    return names_metadata


def _leaf_errors(error: BaseException) -> list[BaseException]:
    if isinstance(error, BaseExceptionGroup):
        return [leaf for nested in error.exceptions for leaf in _leaf_errors(nested)]
    return [error]


def _describe_error(error: BaseException) -> str:
    # This text reaches the model, Session history and logs, so it names only facts this code
    # chose: an error's own text can quote the request URL, a header value, or whatever the
    # server put in a JSON-RPC error, any of which can carry a credential.
    if isinstance(error, _ToolCallRejectedError):
        return str(error)
    status_code = _status_code(error)
    if status_code is not None:
        # The phrase comes from the status code, not the response: an HTTP/1.1 server writes
        # its own reason phrase, which can hold anything.
        try:
            return f"HTTP {status_code} {HTTPStatus(status_code).phrase}"
        except ValueError:
            return f"HTTP {status_code}"
    name = type(error).__name__
    if name not in MCP_ERROR_NAMES:
        return name
    if isinstance(error.__context__, TimeoutError):
        return "McpError: the request timed out"
    code = getattr(getattr(error, "error", None), "code", None)
    return f"McpError {code}" if isinstance(code, int) else "McpError"


__all__ = [
    "DEFAULT_MCP_HTTP_RETRY_POLICY",
    "DEFAULT_MCP_HTTP_TRANSPORT_POLICY",
    "McpClientInfo",
    "McpCredentialRejectedError",
    "McpCredentialUnavailableError",
    "McpHttpCapabilityHost",
    "McpHttpClient",
    "McpHttpEndpoint",
    "McpHttpListToolsRequest",
    "McpHttpReadResourceRequest",
    "McpHttpReadResourceResult",
    "McpHttpRetryPolicy",
    "McpHttpToolCallRequest",
    "McpHttpTransportPolicy",
    "McpOAuthRequiredError",
    "McpRequestError",
    "McpRequestTimeoutError",
    "McpServerUnreachableError",
    "StreamableHttpMcpClient",
]
