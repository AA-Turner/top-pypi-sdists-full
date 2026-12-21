"""Mistral connector requests for complete Harness hosts: bootstrap, then MCP or HTTP through the
gateway.

``GET /v1/connectors/bootstrap`` describes the Session user's connectors in one request: whether
each is ready, its tools and instructions. The connectors gateway
(``/v1/connectors-gateway/{connector}/mcp``) lists and calls a connector's tools as MCP JSON-RPC,
under the user's default credential or the one ``X-Credentials-Name`` names, and leaves out the
tools an admin blocked. ``GET /v1/connectors/{connector}`` describes one connector, for those the
gateway does not serve. ``/v1/connectors-gateway/{connector}/http/{path}`` sends a request on to an
HTTP connector's own server, with the connector's credential.
It also reads a connector's MCP resources, such as the files of its skills.

The host passes the HTTP client its identity rides on: a Workflow client applies the executing
identity in a request hook and holds no key, so a request sent on any other client would answer
for the wrong user.
"""

import asyncio
import base64
import itertools
import json
import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from typing import Literal
from urllib.parse import quote

import httpx
from mistralai.client.httpclient import AsyncHttpClient
from pydantic import JsonValue, ValidationError

from ..capabilities.models import (
    McpRemoteToolDefinition,
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCallSucceeded,
)
from ..capabilities.plugins.mcp import McpCredentialRejectedError
from ..capabilities.plugins.mistral_connectors import MistralConnectorNotFoundError
from ..http import parse_retry_after
from ..logging import get_logger
from .mcp import build_mcp_tool_call_result, mcp_types
from .mcp_results import from_mcp_result, with_structured_content_from_text

logger = get_logger(__name__)

_ACCEPT = "application/json, text/event-stream"
_PROTOCOL_VERSION = "2025-06-18"
_REQUEST_ID = 1
_ERROR_MAX_CHARS = 300
# The header that picks a connector's named login at the gateway.
CREDENTIALS_NAME_HEADER = "X-Credentials-Name"
# The header whose JSON object the gateway copies onto the usage record of a request.
_METADATA_HEADER = "x-metadata"
# The gateway's RFC 9209 `Proxy-Status` details for the refusals it writes itself. Only these are
# classified: the same status from the edge, or from a deployment without the gateway route, is not.
_PROTOCOL_MISMATCH = 'details="connector_protocol_mismatch"'
_NOT_FOUND = 'details="connector_not_found"'
_CONNECTION_UNAVAILABLE = 'details="connector_connection_unavailable"'
# The member of a `Proxy-Status` that says a proxy failed the request itself (RFC 9209): the gateway
# writes one on each failure of its own, such as the connector's server timing out, and none on an
# answer it passes on from the server.
_PROXY_ERROR = re.compile(r"(?:^|;)\s*error=")
# HTTP 403: the Session user may not use the connector, which no retry or sign-in changes.
_ACCESS_REFUSALS = {
    'details="connector_permission_denied"': "this user may not use it",
    'details="connector_deactivated"': "its owner deactivated it",
    'details="http_proxy_disabled"': "its HTTP proxy is turned off",
}
# A connector's tools come in pages; more than this many means the server repeats itself.
_MAX_TOOL_PAGES = 100
_RATE_LIMIT_MAX_ATTEMPTS = 6
_RATE_LIMIT_BASE_DELAY_SECONDS = 0.5
_RATE_LIMIT_MAX_DELAY_SECONDS = 8.0
# A request waits out rate limits about that long in all, then fails with the 429 the caller sees.
_RATE_LIMIT_BUDGET_SECONDS = 60.0
_MAX_FILTERED_CONNECTOR_REFS = 50
# The JSON-RPC answer around a resource's content: JSON escapes one byte in at most 6 characters,
# such as \u0001, and base64 takes 4 for 3. The rest of the answer and its SSE framing take far less
# than the margin.
_RESOURCE_ESCAPE_FACTOR = 6
_RESOURCE_ANSWER_MARGIN_BYTES = 64 * 1024
_PATH_CHANGING_CHARACTERS = frozenset("/\\?#%")


class ConnectorAuthenticationRequiredError(McpCredentialRejectedError):
    """The Session user holds no usable credential for the connector: the default or the named one.

    The gateway answers HTTP 401 both when no credential exists and when the connector's server
    refused the stored one. Either way the user signs in to the connector again, and no retry
    helps, so a Workflow activity fails at once.
    """


class ConnectorMcpNotSupportedError(RuntimeError):
    """The connector exposes no MCP-compatible tool interface."""


class ConnectorHttpNotSupportedError(RuntimeError):
    """The connector is no HTTP connector: the gateway sends no request on to its server."""


class ConnectorGatewayError(RuntimeError):
    """The connectors gateway, or a proxy before it, failed an HTTP connector's request itself, as
    its ``Proxy-Status`` says, for a reason no other error names: such as the server timing out or
    unreachable, or the gateway's rate limit. Not the server's own answer."""


class ConnectorHttpAnswerTooLargeError(RuntimeError):
    """A connector's server answered, through the gateway, with more bytes than the caller reads."""


class ConnectorHttpAnswerEncodedError(RuntimeError):
    """A connector's server answered, through the gateway, compressed though asked not to: its size
    once decompressed is unknown until read, so it is not read."""


@dataclass(frozen=True, slots=True)
class ConnectorHttpAnswer:
    """What an HTTP connector's server answered, through the gateway: any status, as sent."""

    status_code: int
    headers: Mapping[str, str]
    """As the transport gives them, which looks names up whatever their case."""
    content: bytes


@dataclass(frozen=True, slots=True)
class BootstrappedConnector:
    """One connector as bootstrap resolved it for this identity.

    ``is_ready`` is the API's own verdict on whether the Session user can call the connector, and
    ``tools`` the tool list it already resolved, without the tools an admin blocked. ``needs_auth``
    separates the two ways a connector can be unready: the user has not connected it, which they
    can fix, or the API failed to reach it, which they cannot. ``instructions`` are those the
    connector's MCP server returned at ``initialize``.
    """

    id: str
    name: str
    is_ready: bool
    tools: tuple[McpRemoteToolDefinition, ...] = ()
    needs_auth: bool = False
    instructions: str | None = None
    display_name: str | None = None
    icon_url: str | None = None
    # The connector template it was created from, such as ``notion`` for ``notion_1a2b``.
    template_ref: str | None = None
    # The SEP-2640 skill entries the API listed, as it sent them, when the request declared the
    # ``skills`` feature.
    skills: tuple[JsonValue, ...] = ()

    @property
    def unreachable(self) -> bool:
        """Whether the API failed to reach the connector, which the user cannot fix."""

        return not self.is_ready and not self.needs_auth


class MistralConnectorsClient:
    """Bootstrap and gateway requests as one identity, on the host's HTTP client, which it keeps."""

    def __init__(
        self,
        http: AsyncHttpClient,
        *,
        server_url: str,
        api_key: str | None,
        timeout_s: float,
        client_name: str,
        metadata: Mapping[str, str] | None = None,
    ) -> None:
        """``metadata`` is the metadata of the Session's model calls. Each gateway request sends it,
        so that the connector usage of the Session has the same attribution as its model usage.
        """

        self._http = http
        # The name the connector's MCP server sees at `initialize`.
        self._client_name = client_name
        self._server_url = server_url.rstrip("/")
        # Only a local run sends its key: a Workflow client's hook adds the identity per request.
        self._api_key = api_key
        # Set on each request: a bare request falls back to httpx's 5 seconds, which a large
        # catalog outlasts.
        self._timeout_s = timeout_s
        # An empty object attributes nothing, so no metadata sends no header.
        self._gateway_headers = (
            {_METADATA_HEADER: json.dumps(dict(metadata), separators=(",", ":"))}
            if metadata
            else {}
        )

    async def bootstrap(
        self,
        *,
        connector_refs: Sequence[str] = (),
        builtin_connectors: Sequence[str] = (),
        supported_features: Sequence[str] = (),
    ) -> list[BootstrappedConnector]:
        """The user's connectors, or only those ``connector_refs`` names (ids or names).

        Built-ins come only when ``builtin_connectors`` names them. An empty ``connector_refs`` asks
        for every connector, and so do more than 50 refs. A server older than the filter answers
        with every connector too, so a caller picks its connectors from the answer by name.
        ``supported_features`` declares what the caller's client supports, such as ``skills``: a
        server that does not know the parameter ignores it.
        """

        params = [("supports_mcp", "true"), ("include_auth_actionable_connectors", "true")]
        # Each ref is a query parameter: past a few dozen, an unfiltered request keeps URLs short.
        if len(connector_refs) <= _MAX_FILTERED_CONNECTOR_REFS:
            params.extend(("connector_refs", ref) for ref in connector_refs)
        params.extend(("builtin_connectors", name) for name in builtin_connectors)
        params.extend(("supported_features", feature) for feature in supported_features)
        response = await self._send("GET", "/v1/connectors/bootstrap", params=params)
        response.raise_for_status()
        return _parse_bootstrap(response.json())

    async def initialize(self, connector: str) -> str | None:
        """The instructions the connector's MCP server gives at ``initialize``, if any."""

        params: JsonValue = {
            "protocolVersion": _PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": self._client_name, "version": "1"},
        }
        initialized = await self._gateway(connector, "initialize", params, credentials_name=None)
        instructions = initialized.get("instructions")
        return instructions if isinstance(instructions, str) else None

    async def get_connector(self, connector: str, *, fetch_user_data: bool) -> dict[str, object]:
        """The connector as the connectors API describes it to this identity, as raw JSON.

        Raw, so a field a newer server drops, or an older one lacks, fails only its own reader.
        """

        _require_path_segment(connector, what="connector")
        response = await self._send(
            "GET",
            f"/v1/connectors/{quote(connector, safe='')}",
            params=[("fetch_user_data", "true" if fetch_user_data else "false")],
        )
        # The connectors API answers 404 for a name or id this identity cannot see.
        if response.status_code == HTTPStatus.NOT_FOUND:
            raise MistralConnectorNotFoundError(connector)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError(f"The connectors API sent no connector object for {connector}")
        return payload

    async def list_tools(
        self, connector: str, *, credentials_name: str | None
    ) -> list[McpRemoteToolDefinition]:
        tools: list[McpRemoteToolDefinition] = []
        cursor: str | None = None
        for _ in range(_MAX_TOOL_PAGES):
            params: dict[str, JsonValue] = {} if cursor is None else {"cursor": cursor}
            page = await self._gateway(
                connector, "tools/list", params, credentials_name=credentials_name
            )
            raw_tools = page.get("tools")
            if not isinstance(raw_tools, list):
                # An unreadable page must not mount the connector with no tools.
                raise ValueError(f"The connectors gateway listed no tool list for {connector}")
            tools.extend(_readable_tools(raw_tools, connector))
            next_cursor = page.get("nextCursor")
            if not isinstance(next_cursor, str) or not next_cursor:
                return tools
            cursor = next_cursor
        raise ValueError(
            f"The connectors gateway listed over {_MAX_TOOL_PAGES} pages of tools for {connector}"
        )

    async def call_tool(
        self,
        connector: str,
        tool_name: str,
        arguments: dict[str, JsonValue],
        *,
        credentials_name: str | None,
        meta: dict[str, JsonValue] | None,
    ) -> McpToolCallResult:
        params: dict[str, JsonValue] = {"name": tool_name, "arguments": arguments}
        if meta:
            params["_meta"] = meta
        answer = await self._gateway(
            connector, "tools/call", params, credentials_name=credentials_name
        )
        return _tool_call_result(answer)

    async def read_resource(
        self, connector: str, uri: str, *, credentials_name: str | None, max_content_bytes: int
    ) -> bytes:
        """The content the connector's MCP server serves for ``uri``: its text as UTF-8, or its
        decoded blob.

        Raises ``ConnectorHttpAnswerTooLargeError`` for content over ``max_content_bytes``: an
        answer too large to hold that much is refused before it is read whole.
        ``ConnectorHttpAnswerEncodedError`` is for a compressed answer, and ``ValueError`` for one
        with no content for ``uri``. The gateway's refusals raise as for a tool call.
        """

        answer = await self._gateway(
            connector,
            "resources/read",
            {"uri": uri},
            credentials_name=credentials_name,
            max_bytes=_RESOURCE_ESCAPE_FACTOR * max_content_bytes + _RESOURCE_ANSWER_MARGIN_BYTES,
        )
        content = _resource_content(answer, uri)
        if len(content) > max_content_bytes:
            raise ConnectorHttpAnswerTooLargeError(
                f"Connector {connector} served over {max_content_bytes} bytes for {uri[:200]}"
            )
        return content

    async def post_http(
        self,
        connector: str,
        path: str,
        json_body: JsonValue,
        *,
        credentials_name: str | None,
        timeout_s: float,
        max_answer_bytes: int,
    ) -> ConnectorHttpAnswer:
        """POST ``json_body`` to ``path`` under an HTTP connector's server, through the gateway.

        Sent once: no wait on a rate limit, as a server that took the request may have acted on
        it. No redirect is followed. ``timeout_s`` bounds the whole request, its answer read
        included. The server's own answer is returned whatever its status; the gateway's own
        refusals raise as for MCP.

        Raises:
            MistralConnectorNotFoundError: The identity sees no connector of that name or id.
            ConnectorAuthenticationRequiredError: The connector has no usable credential.
            McpCredentialRejectedError: The gateway refuses the connector to this identity, its
                owner deactivated it, or its HTTP proxy is turned off.
            ConnectorHttpNotSupportedError: The connector is not an HTTP connector.
            ConnectorGatewayError: The gateway failed the request itself for another reason, such
                as the server timing out or unreachable, or its own rate limit.
            ConnectorHttpAnswerTooLargeError: The answer is over ``max_answer_bytes``.
            ConnectorHttpAnswerEncodedError: The answer has a ``Content-Encoding`` other than
                ``identity``, such as ``gzip``.
            TimeoutError: The request took over ``timeout_s``.
            ValueError: A connector name or a path segment would change the request path.
        """

        _require_path_segment(connector, what="connector")
        for segment in path.split("/"):
            _require_path_segment(segment, what="path")
        # Uncompressed, so that max_answer_bytes bounds what is read: an answer compressed anyway is
        # refused, and the read counts the bytes as sent.
        headers = {**self._gateway_request_headers(credentials_name), "Accept-Encoding": "identity"}
        request = self._request(
            "POST",
            f"/v1/connectors-gateway/{quote(connector, safe='')}/http/"
            + "/".join(quote(segment, safe="") for segment in path.split("/")),
            json_body=json_body,
            headers=headers,
            timeout_s=timeout_s,
        )
        async with asyncio.timeout(timeout_s):
            response = await self._http.send(request, stream=True, follow_redirects=False)
            try:
                _raise_for_refusal(connector, path, response, protocol="http")
                content = await _capped_content(response, max_answer_bytes, connector)
            finally:
                await response.aclose()
        return ConnectorHttpAnswer(
            status_code=response.status_code, headers=response.headers, content=content
        )

    def _gateway_request_headers(self, credentials_name: str | None) -> dict[str, str]:
        """The headers of each gateway request, MCP or HTTP: the Session's metadata, and the
        connector's named login if any."""
        headers = dict(self._gateway_headers)
        if credentials_name is not None:
            headers[CREDENTIALS_NAME_HEADER] = credentials_name
        return headers

    async def _gateway(
        self,
        connector: str,
        method: str,
        params: JsonValue,
        *,
        credentials_name: str | None,
        max_bytes: int | None = None,
    ) -> dict[str, object]:
        _require_path_segment(connector, what="connector")
        path = f"/v1/connectors-gateway/{quote(connector, safe='')}/mcp"
        body: JsonValue = {"jsonrpc": "2.0", "id": _REQUEST_ID, "method": method, "params": params}
        headers = self._gateway_request_headers(credentials_name)
        if max_bytes is not None:
            # Uncompressed, so that max_bytes bounds what is read, as for post_http.
            headers["Accept-Encoding"] = "identity"
        response = await self._send(
            "POST",
            path,
            json_body=body,
            accept=_ACCEPT,
            headers=headers,
            stream=max_bytes is not None,
        )
        try:
            # The gateway's refusals are told by status and headers alone, before any body is read.
            _raise_for_refusal(connector, method, response, protocol="mcp")
            # Any other refusal raises the transport library's own error (httpx, or httpx2 under
            # mistralai 3.x).
            response.raise_for_status()
            if max_bytes is None:
                text = response.text
            else:
                text = (await _capped_content(response, max_bytes, connector)).decode("utf-8")
        finally:
            if max_bytes is not None:
                await response.aclose()
        content_type = response.headers.get("content-type", "")
        return _json_rpc_result(text, content_type, method)

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Sequence[tuple[str, str]] = (),
        json_body: JsonValue = None,
        accept: str = "application/json",
        headers: Mapping[str, str] | None = None,
        timeout_s: float | None = None,
    ) -> httpx.Request:
        request_headers = {"Accept": accept, **(headers or {})}
        if self._api_key is not None:
            request_headers["Authorization"] = f"Bearer {self._api_key}"
        return self._http.build_request(
            method,
            f"{self._server_url}{path}",
            params=list(params),
            headers=request_headers,
            json=json_body,
            timeout=self._timeout_s if timeout_s is None else timeout_s,
        )

    async def _send(
        self,
        method: str,
        path: str,
        *,
        params: Sequence[tuple[str, str]] = (),
        json_body: JsonValue = None,
        accept: str = "application/json",
        headers: Mapping[str, str] | None = None,
        stream: bool = False,
    ) -> httpx.Response:
        """Send one request, waiting out the rate limit; a 429 that outlasts it is returned.

        The connectors API and its gateway refuse a rate-limited request before it runs, so
        sending it again cannot run a tool twice. With ``stream``, the answer's body is not read:
        the caller reads it and closes the answer.
        """

        waited = 0.0
        for attempt in itertools.count():
            request = self._request(
                method, path, params=params, json_body=json_body, accept=accept, headers=headers
            )
            response = await self._http.send(request, stream=stream)
            if response.status_code != HTTPStatus.TOO_MANY_REQUESTS:
                return response
            if stream:
                # Its body is never read: the status and headers say all a retry needs.
                await response.aclose()
            waited_after = await _await_rate_limit(response.headers, attempt, waited)
            if waited_after is None:
                return response
            logger.debug("connectors API rate-limited a request", path=path, attempt=attempt + 1)
            waited = waited_after
        raise AssertionError("unreachable: the loop either returns or raises")


def _raise_for_refusal(
    connector: str, method: str, response: httpx.Response, *, protocol: Literal["mcp", "http"]
) -> None:
    """Raise the error for a refusal the gateway wrote itself, as its ``Proxy-Status`` says.

    A status without the gateway's mark, such as one from the connector's own server, raises
    nothing here.
    """

    status = response.status_code
    proxy_status = response.headers.get("proxy-status", "")
    if protocol == "mcp" and not response.is_success:
        logger.info(
            "connectors gateway refused a request",
            connector=connector,
            method=method,
            status=status,
        )
    elif protocol == "http" and _PROXY_ERROR.search(proxy_status):
        # Only the gateway's own refusals carry a Proxy-Status error; the server's go to the caller.
        logger.info(
            "connectors gateway refused an HTTP request",
            connector=connector,
            path=method,
            status=status,
        )
    if status == HTTPStatus.NOT_FOUND and _NOT_FOUND in proxy_status:
        raise MistralConnectorNotFoundError(connector)
    if status == HTTPStatus.UNAUTHORIZED and _CONNECTION_UNAVAILABLE in proxy_status:
        raise ConnectorAuthenticationRequiredError(
            f"The connectors gateway answered HTTP 401 for {connector}: no usable login"
        )
    if status == HTTPStatus.FORBIDDEN:
        for mark, why in _ACCESS_REFUSALS.items():
            if mark in proxy_status:
                raise McpCredentialRejectedError(
                    f"The connectors gateway answered HTTP 403 for {connector}: {why}"
                )
    if status == HTTPStatus.BAD_REQUEST and _PROTOCOL_MISMATCH in proxy_status:
        if protocol == "http":
            raise ConnectorHttpNotSupportedError(f"Connector {connector} is not an HTTP connector")
        raise ConnectorMcpNotSupportedError(f"Connector {connector} does not support MCP")
    if protocol == "http" and _PROXY_ERROR.search(proxy_status):
        # Any other failure of the gateway's own, not the server's answer.
        raise ConnectorGatewayError(
            f"The connectors gateway answered HTTP {status} for {connector}: "
            f"{proxy_status[:_ERROR_MAX_CHARS]}"
        )


async def _capped_content(response: httpx.Response, max_bytes: int, connector: str) -> bytes:
    """The answer's body, read until it passes ``max_bytes``, when reading stops.

    A compressed body is refused unread: decompressing even one chunk of it could take far more
    memory than ``max_bytes``. Any other is read as sent, as httpx decodes no identity body, so
    each byte counted is one sent. (``aiter_raw`` would count the same bytes, but refuses a body
    the transport already read, as a mock transport does.)
    """

    encoding = response.headers.get("content-encoding", "").strip().lower()
    if encoding not in ("", "identity"):
        raise ConnectorHttpAnswerEncodedError(
            f"Connector {connector} answered with the content encoding {encoding[:32]!r}, "
            "not identity"
        )
    chunks: list[bytes] = []
    size = 0
    async for chunk in response.aiter_bytes():
        size += len(chunk)
        if size > max_bytes:
            raise ConnectorHttpAnswerTooLargeError(
                f"Connector {connector} answered with over {max_bytes} bytes"
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _require_path_segment(value: str, *, what: str) -> None:
    """Refuse a name that would leave its URL path segment, even once encoded.

    Encoding keeps ``/`` or ``?`` inside the segment, but the HTTP client still resolves the dot
    segments ``.`` and ``..``, which would send the request to another route.
    """

    leaves_segment = value in ("", ".", "..") or not _PATH_CHANGING_CHARACTERS.isdisjoint(value)
    if leaves_segment or not value.isprintable():
        raise ValueError(f"The {what} name {value!r} would change the connectors API request path")


async def _await_rate_limit(
    headers: Mapping[str, str], attempt: int, waited: float
) -> float | None:
    """Wait out one rate-limited connectors API request, and return the request's total wait.

    Return ``None`` without waiting once the request has used its attempts or its wait budget, or
    the server asks for a longer wait than the budget has left: the caller then fails with the 429.

    The server's ``Retry-After`` is a floor: retrying before it spends an attempt on a
    request the server already said it rejects. Otherwise the delay doubles per attempt. Either way
    the delay gets jitter: a Session probes many connectors at once, and without it every one comes
    back at the same instant and is rejected together.
    """

    remaining = _RATE_LIMIT_BUDGET_SECONDS - waited
    if attempt >= _RATE_LIMIT_MAX_ATTEMPTS - 1 or remaining <= 0:
        return None
    spread = random.random()  # noqa: S311 - spreading retries, not a secret
    server_delay = parse_retry_after(headers.get("retry-after"))
    if server_delay is None:
        backoff = _RATE_LIMIT_BASE_DELAY_SECONDS * (2**attempt)
        delay = min(backoff, _RATE_LIMIT_MAX_DELAY_SECONDS) * (0.5 + spread)
    elif server_delay > remaining:
        return None
    else:
        delay = server_delay * (1 + 0.5 * spread)
    # Jitter must not stretch the last wait past the budget, which still leaves Retry-After a floor.
    delay = min(delay, remaining)
    await asyncio.sleep(delay)
    return waited + delay


def _json_rpc_result(body: str, content_type: str, method: str) -> dict[str, object]:
    """The JSON-RPC result of one request, answered as JSON or as SSE events."""

    if content_type.lower().startswith("text/event-stream"):
        normalized = body.replace("\r\n", "\n").replace("\r", "\n")
        events = normalized.split("\n\n")
        messages = [json.loads(data) for event in events if (data := _sse_data(event))]
    else:
        messages = [json.loads(body)]
    message = next(
        (item for item in messages if isinstance(item, dict) and item.get("id") == _REQUEST_ID),
        None,
    )
    if message is None:
        raise ValueError("The connectors gateway answered with no JSON-RPC response")
    error = message.get("error")
    if error is not None:
        raise RuntimeError(_json_rpc_error_text(error, method))
    answer = message.get("result")
    if not isinstance(answer, dict):
        raise ValueError("The connectors gateway answered with no JSON-RPC result")
    return answer


def _json_rpc_error_text(error: object, method: str) -> str:
    """Name a JSON-RPC error as the MCP HTTP host does: by its code, plus the server's message for a
    tool call only, which the model needs to fix its arguments."""

    code = error.get("code") if isinstance(error, dict) else None
    message = error.get("message") if isinstance(error, dict) else None
    if not isinstance(code, int):
        return "McpError"
    if method == "tools/call" and isinstance(message, str) and message:
        return f"McpError {code}: {message[:_ERROR_MAX_CHARS]}"
    return f"McpError {code}"


def _sse_data(event: str) -> str:
    lines = event.split("\n")
    return "\n".join(
        line.removeprefix("data:").removeprefix(" ") for line in lines if line.startswith("data:")
    )


def _tool_call_result(answer: dict[str, object]) -> McpToolCallResult:
    result = mcp_types.CallToolResult.model_validate(answer)
    # As the MCP hosts do: the server's blocks, its structured content only when sent, and its
    # `_meta` as metadata. Their conversion reads the error flag by its wire name, `isError`, which
    # MCP 1 and 2 both accept.
    converted = build_mcp_tool_call_result(result)
    if isinstance(converted, McpToolCallSucceeded):
        return converted
    parts = with_structured_content_from_text(from_mcp_result(result))
    # A failure has no metadata, so the server's `_meta` stays in its annotations.
    return McpToolCallFailed(
        message=parts.error_message,
        content=parts.content,
        structured_content=parts.structured_content,
        annotations=parts.meta or {},
    )


def _resource_content(answer: dict[str, object], uri: str) -> bytes:
    contents = answer.get("contents")
    if not isinstance(contents, list):
        raise ValueError("The connectors gateway answered resources/read with no contents")
    # A server may answer with the contents of several resources: only the one asked for is read,
    # so another one's malformed entry does not fail the read.
    entry = next(
        (item for item in contents if isinstance(item, dict) and item.get("uri") == uri), None
    )
    if entry is None:
        raise ValueError(f"The connectors gateway served no content for {uri[:200]}")
    if "text" in entry:
        return mcp_types.TextResourceContents.model_validate(entry).text.encode("utf-8")
    blob = mcp_types.BlobResourceContents.model_validate(entry).blob
    # Line breaks and spaces, as in MIME-wrapped base64, change no byte: only they are dropped, and
    # any other character outside the alphabet still fails the read.
    return base64.b64decode("".join(blob.split()), validate=True)


def _parse_bootstrap(payload: object) -> list[BootstrappedConnector]:
    """Read the bootstrap response, skipping any connector it could not describe.

    A connector the API failed on carries its own ``bootstrap_errors`` and no tools; it is reported
    as not ready rather than dropped, and ``auth_action`` then says whether connecting it is what
    it lacks.
    """

    if not isinstance(payload, dict):
        raise ValueError("The connectors bootstrap response is not an object")
    rows = payload.get("connectors")
    if not isinstance(rows, list):
        raise ValueError("The connectors bootstrap response carries no connector list")
    bootstrapped: list[BootstrappedConnector] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        identifier, name = row.get("id"), row.get("name")
        if not isinstance(identifier, str) or not isinstance(name, str):
            continue
        status = row.get("status")
        system_prompt = row.get("system_prompt")
        display_name = row.get("display_name")
        icon_url = row.get("icon_url")
        template_ref = row.get("template_ref")
        raw_skills = row.get("skills")
        bootstrapped.append(
            BootstrappedConnector(
                id=identifier,
                name=name,
                is_ready=bool(status.get("is_ready")) if isinstance(status, dict) else False,
                tools=tuple(_readable_tools(row.get("tools"), name)),
                needs_auth=isinstance(row.get("auth_action"), dict),
                instructions=system_prompt if isinstance(system_prompt, str) else None,
                display_name=display_name if isinstance(display_name, str) else None,
                icon_url=icon_url if isinstance(icon_url, str) else None,
                template_ref=template_ref if isinstance(template_ref, str) else None,
                skills=tuple(raw_skills) if isinstance(raw_skills, list) else (),
            )
        )
    return bootstrapped


def _readable_tools(raw_tools: object, connector: str) -> list[McpRemoteToolDefinition]:
    """The tools of a listing, without one this Harness cannot read: the others stay."""

    tools: list[McpRemoteToolDefinition] = []
    for raw_tool in raw_tools if isinstance(raw_tools, list) else []:
        try:
            tools.append(McpRemoteToolDefinition.model_validate(raw_tool))
        except ValidationError:
            logger.warning("connector tool skipped: unreadable", connector=connector)
    return tools


__all__ = [
    "CREDENTIALS_NAME_HEADER",
    "BootstrappedConnector",
    "ConnectorAuthenticationRequiredError",
    "ConnectorGatewayError",
    "ConnectorHttpAnswer",
    "ConnectorHttpAnswerEncodedError",
    "ConnectorHttpAnswerTooLargeError",
    "ConnectorHttpNotSupportedError",
    "ConnectorMcpNotSupportedError",
    "MistralConnectorsClient",
]
