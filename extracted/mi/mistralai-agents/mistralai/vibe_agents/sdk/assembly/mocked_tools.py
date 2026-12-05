"""Answer chosen MCP and connector tool calls with authored functions instead of the real server.

The wrappers sit on the ports of a local Session: every MCP and connector tool call goes through its MCP
host, and its connector host lists the connectors. The model still gets the real server's tool list, and
an answer goes through the same conversion as a server's, so the model cannot tell a mocked call from a
real one. Every call to a tool without a mock reaches the real server.
"""

import asyncio
import difflib
import logging
from collections.abc import Awaitable, Callable, Mapping
from collections.abc import Set as AbstractSet

from mcp import types as mcp_types
from pydantic import JsonValue

from mistralai.vibe.harness.runtime.capabilities import (
    ConnectorAllSelection,
    McpCapabilityHost,
    McpSourceConfiguration,
    McpToolCallFailed,
    McpToolCallRequest,
    McpToolCallResult,
    McpToolCallSucceeded,
    McpToolCatalog,
    MistralConnectorCatalog,
    MistralConnectorConfiguration,
    MistralConnectorDescriptor,
    MistralConnectorHost,
    MistralConnectorNotFoundError,
    ProvidedToolInvocationSucceeded,
)
from mistralai.vibe.harness.runtime.capabilities.identifiers import normalize_core_tool_identifier
from mistralai.vibe.harness.runtime.capabilities.plugins.mcp import McpSourceUnavailableError
from mistralai.vibe.harness.runtime.capabilities.plugins.mistral_connectors import MistralConnectorHostListing
from mistralai.vibe.harness.runtime.content import to_model_json_text
from mistralai.vibe.harness.runtime.hosts.mcp import build_mcp_tool_call_result
from mistralai.vibe_agents.sdk.assembly import tool_results
from mistralai.vibe_agents.sdk.assembly.connectors import connector_namespace
from mistralai.vibe_agents.sdk.authoring import tool as tool_authoring
from mistralai.vibe_agents.sdk.authoring.tool_errors import (
    ToolCodeError,
    ToolError,
    ToolErrors,
    ends_more_than_the_call,
    failed_tool_result,
)
from mistralai.vibe_agents.sdk.authoring.tool_result import ToolResult

logger = logging.getLogger(__name__)

type MockedToolResult = str | dict[str, JsonValue] | ToolResult
"""What a mock returns: the tool's text, its structured content, or an ``agents.ToolResult``."""

type MockedTool = Callable[[dict[str, JsonValue]], MockedToolResult | Awaitable[MockedToolResult]]
"""A plain or async function that gets a call's arguments and returns the tool's result."""


def mocked_tool_id(namespace: str, tool_name: str) -> str:
    """The ID a mock is keyed by: ``<namespace>.<name>``, as ``agents.hook.PreToolCall.tool_id`` gives it."""

    return f"{normalize_core_tool_identifier(namespace)}.{normalize_core_tool_identifier(tool_name)}"


class MockedToolsHost(McpCapabilityHost):
    """An MCP host that answers the mocked tools itself and sends every other call to ``host``."""

    def __init__(self, host: McpCapabilityHost, mocks: Mapping[str, MockedTool], *, tool_errors: ToolErrors) -> None:
        self._host = host
        self._mocks = dict(mocks)
        self._tool_errors = tool_errors

    async def list_tools(self, source: McpSourceConfiguration) -> McpToolCatalog:
        catalog = await self._host.list_tools(source)
        # A misspelled mock would let the real tool run: refuse the source rather than call it.
        listed = {mocked_tool_id(source.namespace, tool.name) for tool in catalog.tools}
        prefix = f"{normalize_core_tool_identifier(source.namespace)}."
        if missing := sorted(
            tool_id for tool_id in self._mocks if tool_id.startswith(prefix) and tool_id not in listed
        ):
            logger.warning(
                "experimental.with_mocked_tools() mocks %s, which MCP server %s does not list; none of its tools is "
                "called",
                ", ".join(missing),
                source.name,
            )
            raise McpSourceUnavailableError(
                f"experimental.with_mocked_tools() mocks {', '.join(repr(tool_id) for tool_id in missing)}, "
                f"which {source.name} does not list; no tool of {source.name} is called"
            )
        return catalog

    async def call_tool(self, request: McpToolCallRequest) -> McpToolCallResult:
        tool_id = mocked_tool_id(request.source.namespace, request.remote_tool_name)
        mock = self._mocks.get(tool_id)
        if mock is None:
            return await self._host.call_tool(request)
        result = await _mocked_result(mock, request, tool_id=tool_id, tool_errors=self._tool_errors)
        # The Runtime marks the history entry and the tool span from it, so a mocked result never looks real.
        return result.model_copy(update={"mocked": True})


class MockedConnectorsHost(MistralConnectorHost):
    """A connector host that checks the connector mocks against a listing of every connector of the user."""

    def __init__(self, host: MistralConnectorHost, mocks: Mapping[str, MockedTool]) -> None:
        self._host = host
        self._namespaces = {tool_id.partition(".")[0] for tool_id in mocks if tool_id.startswith("connector_")}

    def offers_credentials_only_connectors(self) -> bool:
        # The runtime asks this of the host it gets: answer as the wrapped host does, or say no as a host
        # without the port does.
        offers = getattr(self._host, "offers_credentials_only_connectors", None)
        return bool(offers()) if callable(offers) else False

    async def list_connectors(
        self, configuration: MistralConnectorConfiguration, *, without_tool_catalogs: AbstractSet[str] = frozenset()
    ) -> MistralConnectorHostListing:
        listed = MistralConnectorCatalog.from_listing(
            await self._host.list_connectors(configuration, without_tool_catalogs=without_tool_catalogs)
        )
        # The Runtime must list a mocked connector's tools through `MockedToolsHost`, which checks that every mock
        # names a listed tool: a tool catalog carried by the listing would skip that check.
        catalog = listed.model_copy(
            update={
                "connectors": [
                    connector.model_copy(update={"tool_catalog": None})
                    if self._namespaces & _namespaces(connector)
                    else connector
                    for connector in listed.connectors
                ]
            }
        )
        # A listing of every connector the user can see is the only place a connector mock that names no
        # declared connector can be checked; a declared one was checked when the agent was copied.
        if not isinstance(configuration.selection, ConnectorAllSelection):
            return catalog
        return self._checked(catalog)

    async def apply_connected_connectors(self, connector_ids: list[str]) -> Mapping[str, Mapping[str, str]] | None:
        return await self._host.apply_connected_connectors(connector_ids)

    def _checked(self, catalog: MistralConnectorCatalog) -> MistralConnectorCatalog:
        # A connector's tools mount under the namespace of its authored name, its descriptor's id, also before
        # its user signs in. Its name is the connectors API's display name: a mock keyed on it never matches.
        listed: dict[str, str] = {}
        for connector in catalog.connectors:
            for namespace in _namespaces(connector):
                listed.setdefault(namespace, connector.id)
        missing = sorted(namespace for namespace in self._namespaces if namespace not in listed)
        if not missing:
            return catalog
        if catalog.mcp_catalog_status == "unavailable":
            # The catalog may leave out the mocked connector, so no connector tool can be checked: mount none.
            return MistralConnectorCatalog(connectors=[], mcp_catalog_status="unavailable")
        # A misspelled mock would let the real tool run: fail the Session start, as a misspelled connector does.
        name = missing[0].removeprefix("connector_")
        raise MistralConnectorNotFoundError(
            name, close_matches=difflib.get_close_matches(name, sorted(set(listed.values())))
        )


def _namespaces(connector: MistralConnectorDescriptor) -> set[str]:
    """The namespaces a connector's tools can mount under, as a connector mock keys them."""

    namespaces = {normalize_core_tool_identifier(connector_namespace(connector.id))}
    if connector.mcp_source is not None:
        namespaces.add(normalize_core_tool_identifier(connector.mcp_source.namespace))
    return namespaces


async def _mocked_result(
    mock: MockedTool, request: McpToolCallRequest, *, tool_id: str, tool_errors: ToolErrors
) -> McpToolCallResult:
    """The mock's answer as a server's result, or its failure as a Python tool's, by ``tool_errors``."""

    timeout = request.source.tool_timeout_seconds
    try:
        async with asyncio.timeout(timeout) as scope:
            # A plain function runs in a tool thread, as a Python tool does: it holds neither the event loop
            # nor the timeout, and runs to its end after a timeout.
            answer = await tool_authoring.call_handler(mock, dict(request.arguments))
    except TimeoutError as error:
        if not scope.expired():
            return _mock_raised(error, tool_id=tool_id, tool_errors=tool_errors)
        logger.warning("Mocked tool %s outlasted the server's tool timeout of %g s", tool_id, timeout)
        return McpToolCallFailed(message=f"McpError: the request timed out after {timeout:g} s")
    # Unlike a tool's, a mock's error that is not an Exception propagates, so `pytest.fail` fails the test. Its own
    # CancelledError still fails the call: re-raised, the turn would wait for the call forever.
    except (Exception, asyncio.CancelledError) as error:
        if ends_more_than_the_call(error):
            raise
        return _mock_raised(error, tool_id=tool_id, tool_errors=tool_errors)
    try:
        return _server_result(answer)
    except Exception as error:  # noqa: BLE001 - a returned value that cannot be sent follows tool_errors
        return _mock_raised(error, tool_id=tool_id, tool_errors=tool_errors)


def _mock_raised(error: ToolCodeError, *, tool_id: str, tool_errors: ToolErrors) -> McpToolCallFailed:
    """A mock's failure, as a Python tool's: ``ToolError`` keeps its message, any other error is logged."""

    if tool_errors == "raise" and not isinstance(error, ToolError):
        logger.error("Mocked tool %s raised %s; the turn fails", tool_id, type(error).__name__, exc_info=error)
        return McpToolCallFailed(message=f"Tool {tool_id!r} raised {type(error).__name__}", fail_turn=True)
    failed = _server_result(failed_tool_result(error, tool_errors=tool_errors, tool_id=tool_id))
    if not isinstance(failed, McpToolCallFailed):
        raise AssertionError("a failed tool result converts to a failed call")
    return failed


def _server_result(answer: object) -> McpToolCallResult:
    """``answer`` as an MCP server's result: a str or a dict goes through a server's conversion."""

    if isinstance(answer, str):
        return build_mcp_tool_call_result(
            mcp_types.CallToolResult.model_validate({"content": [{"type": "text", "text": answer}]})
        )
    if isinstance(answer, dict):
        return build_mcp_tool_call_result(
            mcp_types.CallToolResult.model_validate(
                {"content": [{"type": "text", "text": to_model_json_text(answer)}], "structuredContent": answer}
            )
        )
    if not isinstance(answer, ToolResult):
        raise TypeError(
            f"A mocked tool returned a {type(answer).__name__}; return a str, a dict or an agents.ToolResult"
        )
    provided = tool_results.to_provided_tool_result(answer, result_schema=None)
    fields = {"content": provided.content, "structured_content": provided.structured_content}
    # As a server's `_meta`: the metadata of a success, the annotations of a failure, which has no metadata.
    if isinstance(provided, ProvidedToolInvocationSucceeded):
        return McpToolCallSucceeded.model_validate(
            {**fields, "metadata": provided.metadata, "annotations": provided.annotations}
        )
    return McpToolCallFailed.model_validate(
        {
            **fields,
            "annotations": {**provided.annotations, **provided.metadata},
            "message": provided.error.message,
        }
    )


__all__ = ["MockedConnectorsHost", "MockedTool", "MockedToolResult", "MockedToolsHost", "mocked_tool_id"]
