"""Prepare MCP catalogs and route their tools through a Host port."""

import asyncio
import difflib
import hashlib
import warnings
from collections import Counter
from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass
from typing import ClassVar, Literal, Protocol, runtime_checkable

from pydantic import Field, JsonValue, TypeAdapter, ValidationError

from ....core import protocol as core_protocol
from ...errors import ToolNameCollisionError
from ...logging import bound_log_ids, get_logger
from ...model import RuntimeModel
from ..callables import CapabilityCallableAdapter
from ..file_pointers import (
    FileInputPointer,
    detect_file_input,
    remap_null_file_input,
)
from ..identifiers import (
    direct_tool_name,
    normalize_core_tool_identifier,
)
from ..mcp_annotations import (
    McpAppMetadata,
    mcp_app_metadata_from_tool,
    mcp_app_running_annotations,
    mcp_integration_running_annotations,
    parse_mcp_tool_hints,
    parse_mcp_tool_ui_metadata,
)
from ..models import (
    DECLARED_TOOLS_NOT_FOUND,
    TOOL_SCHEMA_NOT_OBJECT,
    CapabilityBindingReference,
    CapabilityInvocation,
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    CapabilitySourceNotice,
    CapabilitySourceSnapshot,
    FailedMcpSourceSnapshot,
    McpHostSourceConfiguration,
    McpHttpSourceConfiguration,
    McpIntegrationMetadata,
    McpRemoteToolDefinition,
    McpSourceConfiguration,
    McpSourceSnapshot,
    McpSourceSnapshotResult,
    McpStdioSourceConfiguration,
    McpToolCallFailed,
    McpToolCallResult,
    McpToolCallSucceeded,
    McpToolCatalog,
    ModelAccess,
    ProvidedToolDefinition,
    ProvidedToolExecutionRoute,
    ProvidedToolInvocation,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
    ProvidedToolKey,
    ProvidedToolNamespaceOwner,
    SessionMaterialization,
    mcp_tool_binding_id,
)
from ..tool_input_schemas import type_is_not_object
from .dynamic import DynamicCapabilityRequest, DynamicMcpToolRoute

logger = get_logger(__name__)

_MCP_TOOL_CATALOG_ADAPTER = TypeAdapter(McpToolCatalog)
_MCP_TOOL_CALL_RESULT_ADAPTER = TypeAdapter(McpToolCallResult)


type McpSourceFailureReason = Literal[
    "credential_rejected",
    "oauth_required",
    "credential_unavailable",
    "unreachable",
    "timeout",
    "request_failed",
]


class McpSourceUnavailableError(RuntimeError):
    """A Host could not reach an MCP source; the message names the cause and never a credential.

    Each reason is its own subclass because a Workflow activity failure carries only the error's
    type name and message, so the reason must survive in the type.
    """

    reason: ClassVar[McpSourceFailureReason] = "request_failed"


class McpCredentialRejectedError(McpSourceUnavailableError):
    """The server answered HTTP 401 or 403: it rejected the credential, or none was sent."""

    reason = "credential_rejected"


class McpOAuthRequiredError(McpCredentialRejectedError):
    """The server answered HTTP 401 with an OAuth challenge to a request that sent no credential."""

    reason = "oauth_required"

    def __init__(self, message: str, *, host_managed: bool = False) -> None:
        super().__init__(message)
        self.host_managed: bool = host_managed


class McpCredentialUnavailableError(McpSourceUnavailableError):
    """A source declares a credential variable the Host's environment does not hold."""

    reason = "credential_unavailable"


class McpServerUnreachableError(McpSourceUnavailableError):
    """No connection to the server could be opened, such as a refused port or an unknown host."""

    reason = "unreachable"


class McpRequestTimeoutError(McpSourceUnavailableError):
    """The server accepted the connection but did not answer in time."""

    reason = "timeout"


# Why the MCP client's cap refused an answer: over its size limit, or compressed, which the
# client asks the server not to send.
type McpAnswerRefusal = Literal["over_limit", "compressed"]


class McpAnswerRefusedError(McpSourceUnavailableError):
    """The client's cap refused a request's answer, in any phase: over the limit, or compressed.

    `StreamableHttpMcpClient.call_tool` turns it into a failed tool result, whose text says
    whether the tool may have run. Out of a listing, no tool ran, and the same answer comes
    again, so a retry cannot help: a Workflow fails the listing at once.
    Not registered below: it travels to a Workflow as the `McpSourceUnavailableError` it
    extends, whose reason, `request_failed`, a caller already knows.
    """

    def __init__(self, message: str, *, refusal: McpAnswerRefusal) -> None:
        super().__init__(message)
        self.refusal: McpAnswerRefusal = refusal


MCP_SOURCE_UNAVAILABLE_ERRORS: dict[str, type[McpSourceUnavailableError]] = {
    error.__name__: error
    for error in (
        McpSourceUnavailableError,
        McpCredentialRejectedError,
        McpOAuthRequiredError,
        McpCredentialUnavailableError,
        McpServerUnreachableError,
        McpRequestTimeoutError,
    )
}


class McpToolCallRequest(RuntimeModel):
    action_id: str
    turn_id: str
    call_id: str
    source: McpSourceConfiguration
    remote_tool_name: str
    arguments: dict[str, JsonValue]
    mcp_app: McpAppMetadata | None = None
    file_input: FileInputPointer | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class McpCapabilityHost(Protocol):
    """List and call MCP tools without putting credentials in Runtime state.

    A Host that cannot report the server's `initialize` instructions returns a catalog
    with `instructions=None`. A Host that still returns a bare list of tools works until
    mistralai-vibe-harness 0.2.0, with a `DeprecationWarning`, and its source gets no
    instructions.
    """

    async def list_tools(
        self,
        source: McpSourceConfiguration,
    ) -> McpToolCatalog: ...

    async def call_tool(
        self,
        request: McpToolCallRequest,
    ) -> McpToolCallResult: ...


@runtime_checkable
class McpFileInputResolver(Protocol):
    """An MCP Host whose call path resolves file-input pointers before invocation."""

    @property
    def resolves_file_inputs(self) -> bool:
        """Whether this Host turns saved file-path pointers back into the server's input fields."""
        ...

    @property
    def rewrites_file_inputs(self) -> bool:
        """Whether fresh capability preparation rewrites eligible base64 schemas on this Host."""
        ...


@runtime_checkable
class McpProcessReleaser(Protocol):
    """Stop the server processes of a Session's stdio MCP sources.

    Only an MCP Host that runs processes implements it. Its processes outlive each Host, so
    the Runtime stops them when a refresh removes or changes their source, and disposes of
    the Session's process server when the Session ends and no process supervisor does it.
    Both only reach this Session's processes, never another Session's on the same sandbox:
    the process server is per Session.
    """

    @property
    def releases_processes(self) -> bool:
        """False for a Host that could run processes but has no way to stop them here."""
        ...

    async def stop_sources(self, sources: Sequence[McpStdioSourceConfiguration]) -> None: ...

    async def dispose_processes(self) -> None: ...


@dataclass(frozen=True, slots=True)
class PreparedMcpSources:
    tools: list[ProvidedToolDefinition]
    model_visible_tools: list[ProvidedToolDefinition]
    snapshots: list[McpSourceSnapshotResult]
    notices: list[CapabilitySourceNotice]
    group_descriptions: dict[str, str]
    """Server instructions by Core tool group name, shown by tool discovery."""


class _McpToolCallableAdapter(CapabilityCallableAdapter):
    def __init__(
        self,
        *,
        host: McpCapabilityHost,
        source: McpSourceConfiguration,
        remote_tool_name: str,
        mcp_app: McpAppMetadata | None = None,
        file_input: FileInputPointer | None = None,
    ) -> None:
        self._host = host
        self._source = source
        self._remote_tool_name = remote_tool_name
        self._mcp_app = mcp_app
        self._file_input = file_input

    async def call(
        self,
        invocation: CapabilityInvocation,
    ) -> CapabilityInvocationResult:
        if not isinstance(invocation, ProvidedToolInvocation):
            return CapabilityInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="capability_contract_error",
                    message="MCP handlers accept only Provided Tool invocations",
                    retryable=False,
                    details=None,
                )
            )
        try:
            # The host's lines about this call, such as the content it replaced, name the tool.
            with bound_log_ids(tool=invocation.tool.qualified_name):
                result = await self._host.call_tool(
                    McpToolCallRequest(
                        action_id=invocation.action_id,
                        turn_id=invocation.turn_id,
                        call_id=invocation.call_id,
                        source=self._source,
                        remote_tool_name=self._remote_tool_name,
                        arguments=remap_null_file_input(
                            dict(invocation.arguments), self._file_input
                        ),
                        mcp_app=self._mcp_app,
                        file_input=self._file_input,
                    )
                )
        except asyncio.CancelledError:
            raise
        except McpCredentialUnavailableError as error:
            # The variable went unset after the tools were listed. The model cannot fix the
            # environment, so it must not retry the call or guess its result.
            return ProvidedToolInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="mcp_credential_unavailable",
                    message=(
                        f"{error}. No request was sent to the server. "
                        "Do not guess what the tool would return."
                    ),
                    retryable=False,
                    details=None,
                )
            )
        except McpCredentialRejectedError as error:
            # A source mounted from a listing that never used its credential, or whose
            # credential broke since, fails here. Only the user can fix it, so the model must
            # not retry the call.
            return ProvidedToolInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="mcp_credential_rejected",
                    message=_credential_rejected_message(self._source, error),
                    retryable=False,
                    details=None,
                )
            )
        except Exception as error:
            return ProvidedToolInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="mcp_tool_execution_failed",
                    message=str(error),
                    retryable=False,
                    details=None,
                )
            )
        try:
            mcp_result = _MCP_TOOL_CALL_RESULT_ADAPTER.validate_python(result)
        except ValidationError as error:
            return CapabilityInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="capability_contract_error",
                    message=f"MCP Host returned an invalid result: {error}",
                    retryable=False,
                    details=None,
                )
            )
        return _mcp_tool_result_to_capability_result(mcp_result)


@dataclass(frozen=True, slots=True)
class _ToolOrigin:
    """The source and remote name of a listed MCP tool."""

    source_id: str
    source_name: str
    tool_name: str


type McpSourceListing = McpToolCatalog | Exception
"""A source's catalog, or the error that listing it raised."""


class SavedMcpToolCatalog(McpToolCatalog):
    """A listed source's catalog as its snapshot saved it, which holds only the tools the
    Runtime kept, with the notices for the tools it left out or could not find, if any."""

    left_out_notices: list[CapabilitySourceNotice] = Field(default_factory=list)


class McpSourceStillUnavailableError(Exception):
    """A failed source that did not answer when it was listed again.

    `notice` is the source's notice from when it failed, which keeps why it failed.
    """

    def __init__(self, source_id: str, notice: CapabilitySourceNotice | None = None) -> None:
        super().__init__(source_id)
        self.notice = notice


async def prepare_mcp_sources(
    sources: list[McpSourceConfiguration],
    host: McpCapabilityHost | None,
    *,
    known_listings: Mapping[str, McpSourceListing] | None = None,
    allow_file_input_rewrite: bool = True,
) -> PreparedMcpSources:
    """Prepare the sources' tools, listing each source not in `known_listings`."""

    if sources and host is None:
        raise ValueError("MCP sources require an McpCapabilityHost")
    if host is None:
        return PreparedMcpSources(
            tools=[], model_visible_tools=[], snapshots=[], notices=[], group_descriptions={}
        )
    file_input_rewrite_enabled = (
        allow_file_input_rewrite
        and isinstance(host, McpFileInputResolver)
        and host.resolves_file_inputs
        and host.rewrites_file_inputs
    )
    _validate_source_ids(sources)

    known = known_listings or {}
    to_list = [source for source in sources if source.id not in known]
    fetched = await asyncio.gather(
        *(host.list_tools(source) for source in to_list),
        return_exceptions=True,
    )
    fetched_by_id = dict(zip((source.id for source in to_list), fetched, strict=True))
    tools: list[ProvidedToolDefinition] = []
    model_visible_tools: list[ProvidedToolDefinition] = []
    # Each tool's source, by binding ID, for collision messages.
    origins: dict[str, _ToolOrigin] = {}
    snapshots: list[McpSourceSnapshotResult] = []
    notices: list[CapabilitySourceNotice] = []
    group_descriptions: dict[str, str] = {}
    for source in sources:
        result = known[source.id] if source.id in known else fetched_by_id[source.id]
        if isinstance(result, asyncio.CancelledError):
            raise result
        if isinstance(result, BaseException):
            if not isinstance(result, Exception):
                raise result
            _record_failed_source(source, _list_failure_notice(source, result), snapshots, notices)
            continue
        try:
            catalog = _validate_mcp_listing(result)
        except ValidationError:
            notice = _source_notice(
                source,
                f"{source.name} tools are unavailable because the server returned an invalid "
                "tool list.",
                reason="invalid_catalog",
            )
            _record_failed_source(source, notice, snapshots, notices)
            continue
        disabled = set(source.disabled_tools)
        only = source.enabled_tools if isinstance(source, McpHostSourceConfiguration) else None
        enabled = [
            tool
            for tool in catalog.tools
            if tool.name not in disabled and (only is None or tool.name in only)
        ]
        available = [tool for tool in enabled if not type_is_not_object(tool.input_schema)]
        saved = isinstance(result, SavedMcpToolCatalog)
        if dropped := [tool.name for tool in enabled if type_is_not_object(tool.input_schema)]:
            notices.append(_dropped_tools_notice(source, dropped))
        elif saved:
            notices.extend(result.left_out_notices)
        # A saved catalog holds only the tools that mounted, so only a fresh one tells which
        # declared tools the source lacks; either notice may come with the other.
        listed = {tool.name for tool in catalog.tools}
        if not saved and (missing := [name for name in only or () if name not in listed]):
            notices.append(_declared_tools_not_found_notice(source, missing))
        # A name the source does not mount (unlisted, disabled or outside enabled_tools) changes
        # nothing, so it is named whatever the reason.
        mounted = {tool.name for tool in enabled}
        if not saved and (
            unknown := [name for name in source.tool_model_access if name not in mounted]
        ):
            notices.append(
                _tool_model_access_not_found_notice(
                    source, unknown, sorted(tool.name for tool in available), listed
                )
            )
        snapshots.append(
            McpSourceSnapshot(source=source, tools=available, instructions=catalog.instructions)
        )
        source_tools = _build_provided_tools(
            source, available, file_input_rewrite_enabled=file_input_rewrite_enabled
        )
        visible_tools = _model_visible_tools(source_tools, available)
        # Only a source that puts searchable tools in its group owns that group's guidance:
        # a source with none would otherwise describe a group another source fills, and Core
        # lists a described group with no programmatic tools as not callable.
        if catalog.instructions is not None and any(
            tool.model_access != "direct" for tool in visible_tools
        ):
            group_descriptions[normalize_core_tool_identifier(source.namespace)] = (
                catalog.instructions
            )
        origins.update(
            (
                mcp_tool_binding_id(source.id, tool.name),
                _ToolOrigin(source.id, source.name, tool.name),
            )
            for tool in available
        )
        tools.extend(source_tools)
        model_visible_tools.extend(visible_tools)
    _validate_route_catalog(tools, origins)
    _validate_direct_model_access(model_visible_tools, origins)
    return PreparedMcpSources(
        tools=tools,
        model_visible_tools=model_visible_tools,
        snapshots=snapshots,
        notices=notices,
        group_descriptions=group_descriptions,
    )


async def list_mcp_sources(
    sources: Sequence[McpSourceConfiguration],
    host: McpCapabilityHost | None,
    *,
    timeout: float | None,
) -> dict[str, McpSourceListing]:
    """List the sources again, each on its own, and return each listing that finished within
    `timeout`, by source id: the catalog, or the error listing it raised. A source that hangs
    does not hide one that answered; listings still running at the timeout are cancelled and
    left out. With no `timeout`, each listing ends within the host's own listing timeout."""

    if not sources or host is None:
        return {}
    listings = {asyncio.ensure_future(host.list_tools(source)): source for source in sources}
    try:
        done, pending = await asyncio.wait(listings, timeout=timeout)
    except BaseException:
        for listing in listings:
            listing.cancel()
        raise
    for listing in pending:
        listing.cancel()
    finished: dict[str, McpSourceListing] = {}
    for listing in done:
        error = listing.exception()
        if error is not None and not isinstance(error, Exception):
            raise error
        finished[listings[listing].id] = error if error is not None else listing.result()
    return finished


def mcp_failures_changed(
    listings: Mapping[str, McpSourceListing],
    notices: Sequence[CapabilitySourceNotice],
) -> bool:
    """Whether listing failed sources again found one that answers, or one that now fails for
    another reason than its notice says, so the catalog must be prepared again."""

    reasons = {notice.source_id: notice.reason for notice in notices}
    return any(
        _listing_reason(listing) != reasons.get(source_id)
        for source_id, listing in listings.items()
    )


def _listing_reason(listing: McpSourceListing) -> str | None:
    if isinstance(listing, McpSourceUnavailableError):
        return listing.reason
    if isinstance(listing, Exception):
        return None
    try:
        # Preparing the catalog warns about a bare list of tools; this check must not repeat it.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            _validate_mcp_listing(listing)
    except ValidationError:
        return "invalid_catalog"
    # A source that answers has no failure reason, which no failed source's notice matches.
    return "recovered"


def known_mcp_listings(
    snapshots: list[McpSourceSnapshotResult],
    relisted: Mapping[str, McpSourceListing],
    notices: Sequence[CapabilitySourceNotice] = (),
) -> dict[str, McpSourceListing]:
    """Every source's listing as already known: a new catalog from `relisted` first; else the
    saved catalog of a listed source, with its notice for the tools left out of it, since a
    new listing that failed says nothing about the tools it mounted; else a failed source's
    new error from `relisted`; else still unavailable, with the source's notice from
    `notices`."""

    notices_by_source = {notice.source_id: notice for notice in notices}
    listings: dict[str, McpSourceListing] = {}
    for snapshot in snapshots:
        source_id = snapshot.source.id
        listing = relisted.get(source_id)
        if listing is not None and not isinstance(listing, Exception):
            listings[source_id] = listing
        elif isinstance(snapshot, McpSourceSnapshot):
            listings[source_id] = SavedMcpToolCatalog(
                tools=snapshot.tools,
                instructions=snapshot.instructions,
                left_out_notices=[
                    notice
                    for notice in notices
                    if notice.source_id == source_id
                    and notice.reason in (TOOL_SCHEMA_NOT_OBJECT, DECLARED_TOOLS_NOT_FOUND)
                ],
            )
        elif source_id in relisted:
            listings[source_id] = relisted[source_id]
        else:
            listings[source_id] = McpSourceStillUnavailableError(
                source_id, notices_by_source.get(source_id)
            )
    return listings


def unchanged_mcp_listings(
    previous: SessionMaterialization,
    sources: Sequence[McpSourceConfiguration],
    *,
    keep_failed: bool = False,
) -> dict[str, McpSourceListing]:
    """Saved listings of healthy `http`/`stdio` `sources` whose listing inputs match `previous`.

    With `keep_failed`, a failed source whose listing inputs match stays unavailable, with its
    notice, instead of being listed again.
    """

    kept = (McpSourceSnapshot, FailedMcpSourceSnapshot) if keep_failed else (McpSourceSnapshot,)
    snapshots_by_id = {
        snapshot.source.id: snapshot
        for snapshot in previous.source_snapshots
        if isinstance(snapshot, kept)
    }
    matching: list[McpSourceSnapshotResult] = [
        snapshot
        for source in sources
        if (key := source._listing_inputs_key) is not None
        and (snapshot := snapshots_by_id.get(source.id)) is not None
        and snapshot.source._listing_inputs_key == key
    ]
    reused = known_mcp_listings(matching, {}, previous.source_notices)
    if reused:
        logger.debug("mcp_listings_reused", reused_source_ids=sorted(reused))
    return reused


def _validate_mcp_listing(result: object) -> McpToolCatalog:
    """Validate what a Host's `list_tools` returned.

    A bare list of tools is what `list_tools` returned before catalogs, so it is wrapped
    in a catalog without instructions rather than rejected.
    """

    if isinstance(result, list):
        warnings.warn(
            "McpCapabilityHost.list_tools returning a list of tools is deprecated and will be "
            "removed in mistralai-vibe-harness 0.2.0; return an McpToolCatalog instead, which "
            "can also carry the server's instructions",
            DeprecationWarning,
            stacklevel=2,
        )
        result = {"tools": result}
    return _MCP_TOOL_CATALOG_ADAPTER.validate_python(result)


def _record_failed_source(
    source: McpSourceConfiguration,
    notice: CapabilitySourceNotice,
    snapshots: list[McpSourceSnapshotResult],
    notices: list[CapabilitySourceNotice],
) -> None:
    snapshots.append(
        FailedMcpSourceSnapshot(
            source=source,
            failure_code="mcp_list_unavailable",
        )
    )
    notices.append(notice)


_UNAVAILABLE_BECAUSE: dict[McpSourceFailureReason, str] = {
    "credential_rejected": "the server rejected the credential",
    "oauth_required": (
        "the server asks for OAuth sign-in and this source sent no credential; send a "
        "token if the server takes one, or connect it as a Connector"
    ),
    "credential_unavailable": "its credential is not available",
    "unreachable": "the server could not be reached",
    "timeout": "the server did not respond in time",
    "request_failed": "the server request failed",
}


_HOST_SOURCE_OAUTH_REQUIRED_BECAUSE = (
    "the server asks for OAuth sign-in and this source sent no credential"
)


def _list_failure_notice(
    source: McpSourceConfiguration,
    error: Exception,
) -> CapabilitySourceNotice:
    if isinstance(error, McpSourceStillUnavailableError) and error.notice is not None:
        return error.notice
    if not isinstance(error, McpSourceUnavailableError):
        # Only errors of the Runtime contract promise a message free of credentials.
        return CapabilitySourceNotice(
            source_id=source.id,
            public_message=f"{source.name} tools are temporarily unavailable.",
            context_message=(
                f"{source.name} tools are temporarily unavailable, so you cannot call them; "
                "they are checked again on later user messages. Do not guess what they would "
                f"return: tell the user that you cannot reach {source.name} right now."
            ),
        )
    because = _unavailable_because(source, error)
    return _source_notice(
        source,
        f"{source.name} tools are unavailable because {because} ({error}).",
        reason=error.reason,
    )


def _unavailable_because(source: McpSourceConfiguration, error: McpSourceUnavailableError) -> str:
    if error.reason == "oauth_required" and (
        not isinstance(source, McpHttpSourceConfiguration)
        or (isinstance(error, McpOAuthRequiredError) and error.host_managed)
    ):
        # Only a static-header HTTP source sends nothing but its configured headers. A Host source
        # or a host-managed HTTP source gets its credential from its Host, so pointing it to a
        # Connector would be wrong. The reason stays as raised, since a later listing is compared
        # against it.
        return _HOST_SOURCE_OAUTH_REQUIRED_BECAUSE
    return _UNAVAILABLE_BECAUSE[error.reason]


def _credential_rejected_message(
    source: McpSourceConfiguration, error: McpCredentialRejectedError
) -> str:
    # No remedy beyond the credential: this plugin knows neither whether the Session offers a
    # sign-in nor the id it would take.
    return (
        f"The call failed because {_unavailable_because(source, error)} ({error}). "
        "Do not retry the call until the credential is fixed, and do not guess what it would "
        f"return: tell the user that {source.name} needs a working credential."
    )


def _source_notice(
    source: McpSourceConfiguration,
    message: str,
    *,
    reason: str | None = None,
) -> CapabilitySourceNotice:
    return CapabilitySourceNotice(
        source_id=source.id,
        public_message=message,
        context_message=f"{message} {_unavailable_guidance(source)}",
        reason=reason,
    )


def _unavailable_guidance(source: McpSourceConfiguration) -> str:
    # The model otherwise tends to answer as if it had called the tools.
    return (
        "You cannot call them; they are checked again when the user sends their next message. "
        f"Do not guess what they would return: tell the user that you cannot reach {source.name} "
        "right now."
    )


def _dropped_tools_notice(
    source: McpSourceConfiguration, tool_names: Sequence[str]
) -> CapabilitySourceNotice:
    names = ", ".join(f"{name!r}" for name in tool_names)
    if len(tool_names) == 1:
        message = (
            f"{source.name} tool {names} is unavailable because the type of its input schema "
            'is not "object".'
        )
        rest = "it"
    else:
        message = (
            f"{source.name} tools {names} are unavailable because the type of their input "
            'schemas is not "object".'
        )
        rest = "them"
    return CapabilitySourceNotice(
        source_id=source.id,
        public_message=message,
        context_message=f"{message} You cannot call {rest}; the other {source.name} tools work.",
        reason=TOOL_SCHEMA_NOT_OBJECT,
    )


def _declared_tools_not_found_notice(
    source: McpSourceConfiguration, tool_names: Sequence[str]
) -> CapabilitySourceNotice:
    """Name the tools a source should mount that its catalog does not list, so a plugin skill that
    needs them does not fail unexplained."""

    names = ", ".join(f"{name!r}" for name in tool_names)
    return _tools_not_found_notice(
        source,
        f"{source.name} does not list the tools {names} that a plugin of this session needs.",
        "You cannot call them: tell the user the plugin may need an update. "
        f"The other {source.name} tools it declares work.",
    )


def _tool_model_access_not_found_notice(
    source: McpSourceConfiguration,
    tool_names: Sequence[str],
    available: Sequence[str],
    listed: Set[str],
) -> CapabilitySourceNotice:
    """Name the tools a source's `tool_model_access` sets that it does not mount, so a misspelled or
    renamed tool does not silently stay out of the model's tool list. A name the server does not
    list comes with the available tool whose name is close; one it lists is left out of the source
    on purpose, so no other tool is suggested. Past a few such names, no hint is computed."""

    names = ", ".join(f"{name!r}" for name in tool_names)
    unlisted = [name for name in tool_names if name not in listed]
    close = {
        name: matches[0]
        for name in (unlisted if len(unlisted) <= _MAX_CLOSE_NAME_HINTS else ())
        if (matches := difflib.get_close_matches(name, available, n=1))
    }
    if len(tool_names) == 1 and close:
        hint = f" (did you mean {next(iter(close.values()))!r}?)"
    elif close:
        hint = " (did you mean " + ", ".join(f"{m!r} for {n!r}" for n, m in close.items()) + "?)"
    else:
        hint = ""
    noun = "tool" if len(tool_names) == 1 else "tools"
    return _tools_not_found_notice(
        source,
        f"{source.name} does not mount the {noun} {names} that its tool_model_access names{hint}.",
        f"The other {source.name} tools work.",
    )


_MAX_CLOSE_NAME_HINTS = 10


def _tools_not_found_notice(
    source: McpSourceConfiguration, message: str, context: str
) -> CapabilitySourceNotice:
    return CapabilitySourceNotice(
        source_id=source.id,
        public_message=message,
        context_message=f"{message} {context}",
        reason=DECLARED_TOOLS_NOT_FOUND,
    )


def without_mcp_tools_not_taking_objects(
    materialization: SessionMaterialization,
) -> SessionMaterialization:
    """``materialization`` without the MCP tools whose input schema's type is not ``object``,
    and with a notice for each source that listed one.

    A Session saved by an earlier release can hold such tools, which Core now refuses, so a
    restore leaves them out as a new listing does.
    """

    dropped: dict[str, list[str]] = {}
    snapshots: list[CapabilitySourceSnapshot] = []
    notices = list(materialization.source_notices)
    for snapshot in materialization.source_snapshots:
        if not isinstance(snapshot, McpSourceSnapshot):
            snapshots.append(snapshot)
            continue
        names = [tool.name for tool in snapshot.tools if type_is_not_object(tool.input_schema)]
        if not names:
            snapshots.append(snapshot)
            continue
        dropped[snapshot.source.id] = names
        snapshots.append(
            snapshot.model_copy(
                update={"tools": [tool for tool in snapshot.tools if tool.name not in set(names)]}
            )
        )
        notices.append(_dropped_tools_notice(snapshot.source, names))
    if not dropped:
        return materialization
    bindings = {
        mcp_tool_binding_id(source_id, name)
        for source_id, names in dropped.items()
        for name in names
    }
    dropped_routes = {
        key: route
        for key, route in materialization.routes.items()
        if isinstance(route, ProvidedToolExecutionRoute) and route.binding.id in bindings
    }
    qualified_names = {route.tool.qualified_name for route in dropped_routes.values()}
    capabilities = materialization.core_capabilities.model_copy(deep=True)
    groups: list[core_protocol.ToolGroupDefinition] = []
    for group in capabilities.tool_groups:
        tools = [tool for tool in group.tools if f"{group.name}.{tool.name}" not in qualified_names]
        # A namespace has a group only while it has tools, as a new listing builds them.
        if tools or not group.tools:
            groups.append(group.model_copy(update={"tools": tools}))
    hook_bindings: list[core_protocol.HarnessHookBinding] = []
    for binding in capabilities.hook_bindings:
        if isinstance(binding.selector, core_protocol.ToolKeysHookSelector):
            tool_keys = [
                key
                for key in binding.selector.tool_keys
                if key.target != "provided" or key.qualified_name not in qualified_names
            ]
            # A hook that matches no tool left gets no binding, as a new listing builds them.
            if not tool_keys:
                continue
            binding = binding.model_copy(
                update={"selector": core_protocol.ToolKeysHookSelector(tool_keys=tool_keys)}
            )
        hook_bindings.append(binding)
    capabilities.tool_groups = groups
    capabilities.hook_bindings = hook_bindings
    return materialization.model_copy(
        update={
            "core_capabilities": capabilities,
            "routes": {
                key: route
                for key, route in materialization.routes.items()
                if key not in dropped_routes
            },
            "source_snapshots": snapshots,
            "source_notices": notices,
        }
    )


def restore_mcp_callable_adapters(
    snapshots: list[McpSourceSnapshotResult],
    host: McpCapabilityHost | None,
    *,
    file_inputs_by_binding_id: Mapping[str, FileInputPointer] | None = None,
) -> dict[str, CapabilityCallableAdapter]:
    """Rebuild the callable adapters of a saved materialization's MCP tools.

    `file_inputs_by_binding_id` carries each rewritten route's persisted
    `FileInputPointer` from `SessionMaterialization.routes`, so restore binds the
    exact pointer saved at prepare time without re-running schema detection. Fails
    fast when a saved route carries a pointer on a host that cannot resolve file
    inputs.
    """
    successful = [snapshot for snapshot in snapshots if isinstance(snapshot, McpSourceSnapshot)]
    if successful and host is None:
        raise ValueError("restoring MCP tools requires an McpCapabilityHost")
    if host is None:
        return {}
    file_inputs = file_inputs_by_binding_id or {}
    file_input_resolvable = isinstance(host, McpFileInputResolver) and host.resolves_file_inputs
    adapters: dict[str, CapabilityCallableAdapter] = {}
    for snapshot in successful:
        for tool in snapshot.tools:
            binding_id = mcp_tool_binding_id(snapshot.source.id, tool.name)
            file_input = file_inputs.get(binding_id)
            if file_input is not None and not file_input_resolvable:
                raise ValueError(
                    f"restoring MCP tool {tool.name!r} with a file_input pointer requires "
                    "an McpCapabilityHost that resolves file inputs"
                )
            adapters[binding_id] = _McpToolCallableAdapter(
                host=host,
                source=snapshot.source,
                remote_tool_name=tool.name,
                mcp_app=_mcp_app_metadata(snapshot.source, tool),
                file_input=file_input,
            )
    return adapters


def build_mcp_dynamic_capability_request(
    request: McpToolCallRequest,
) -> DynamicCapabilityRequest:
    """Build the Runtime-owned dynamic route request for one MCP tool call."""

    route = DynamicMcpToolRoute(
        source=request.source,
        remote_tool_name=request.remote_tool_name,
        mcp_app=request.mcp_app,
        file_input=request.file_input,
    )
    return DynamicCapabilityRequest(
        route_id=route.expected_route_id(),
        invocation=ProvidedToolInvocation(
            action_id=request.action_id,
            turn_id=request.turn_id,
            call_id=request.call_id,
            tool=ProvidedToolKey(
                namespace=request.source.namespace,
                name=request.remote_tool_name,
            ),
            arguments=dict(request.arguments),
        ),
        route=route,
    )


def _build_provided_tools(
    source: McpSourceConfiguration,
    tools: list[McpRemoteToolDefinition],
    *,
    file_input_rewrite_enabled: bool = False,
) -> list[ProvidedToolDefinition]:
    namespace = normalize_core_tool_identifier(source.namespace)
    provided: list[ProvidedToolDefinition] = []
    for tool, (core_name, suffix) in zip(tools, _disambiguate_tool_names(tools), strict=True):
        # App-only tools are never shown to the model; keep their original schema for MCP Apps.
        card = (
            detect_file_input(tool.input_schema)
            if file_input_rewrite_enabled
            and parse_mcp_tool_ui_metadata(tool.meta).is_model_visible()
            else None
        )
        provided.append(
            ProvidedToolDefinition(
                key=ProvidedToolKey(namespace=namespace, name=core_name),
                description=(
                    card.rewrite_description(tool.description) if card else tool.description
                ),
                input_schema=card.rewritten_schema if card else tool.input_schema,
                output_schema=tool.output_schema,
                model_access=_tool_model_access(source, tool.name),
                direct_name=_direct_name(source, tool.name, suffix),
                binding=CapabilityBindingReference(id=mcp_tool_binding_id(source.id, tool.name)),
                running_annotations={
                    **mcp_app_running_annotations(_mcp_app_metadata(source, tool)),
                    **mcp_integration_running_annotations(_source_integration(source)),
                },
                annotations=parse_mcp_tool_hints((tool.model_extra or {}).get("annotations")),
                namespace_owner=ProvidedToolNamespaceOwner(
                    type=source.transport,
                    key=source.namespace_owner_key,
                ),
                file_input=card.to_pointer() if card else None,
            )
        )
    return provided


def _tool_model_access(source: McpSourceConfiguration, remote_tool_name: str) -> ModelAccess:
    """How the model reaches one tool: its `tool_model_access` entry, else the source's."""

    return source.tool_model_access.get(remote_tool_name, source.model_access)


def _disambiguate_tool_names(tools: Sequence[McpRemoteToolDefinition]) -> list[tuple[str, str]]:
    candidates = {tool.name: normalize_core_tool_identifier(tool.name) for tool in tools}
    counts = Counter(candidates.values())
    resolved = {
        raw: (candidate, "")
        for raw, candidate in candidates.items()
        if counts[candidate] == 1 or raw == candidate
    }
    used = {name for name, _ in resolved.values()}
    for raw in sorted(candidates.keys() - resolved.keys()):
        candidate = candidates[raw]
        digest = hashlib.sha256(raw.encode()).hexdigest()
        for n in range(8, len(digest) + 1):
            suffix = f"_{digest[:n]}"
            if f"{candidate}{suffix}" not in used:
                resolved[raw] = (f"{candidate}{suffix}", suffix)
                used.add(f"{candidate}{suffix}")
                break
        else:
            raise ValueError("Unable to resolve deterministic MCP name collision")
    return [resolved[tool.name] for tool in tools]


def _direct_name(
    source: McpSourceConfiguration, remote_tool_name: str, suffix: str = ""
) -> str | None:
    # The model calls direct tools without their namespace, so the source name keeps
    # same-named tools from different sources distinct. Only the model-visible name
    # carries it: the stable ID stays `<namespace>.<core tool name>` in every mode,
    # so a permission rule or hook keeps matching when the model access changes.
    if _tool_model_access(source, remote_tool_name) == "programmatic":
        return None
    return direct_tool_name(source.name, remote_tool_name) + suffix


def _model_visible_tools(
    provided_tools: list[ProvidedToolDefinition],
    remote_tools: list[McpRemoteToolDefinition],
) -> list[ProvidedToolDefinition]:
    return [
        provided_tool
        for provided_tool, remote_tool in zip(provided_tools, remote_tools, strict=True)
        if parse_mcp_tool_ui_metadata(remote_tool.meta).is_model_visible()
    ]


def _mcp_app_metadata(
    source: McpSourceConfiguration,
    tool: McpRemoteToolDefinition,
) -> McpAppMetadata | None:
    connector_id: str | None = None
    mount_ref: str | None = None
    if isinstance(source, McpHostSourceConfiguration):
        connector_id = source.mcp_app_connector_id
    elif isinstance(source, McpStdioSourceConfiguration) and source.plugin is not None:
        # A plugin's server has no connector: its source id, `plugin:<name>:<server>`, names the
        # server, and the mount reference the plugin version, a host reads the View's `ui://`
        # resource from.
        connector_id = source.id
        mount_ref = source.plugin.mount_ref
    return mcp_app_metadata_from_tool(
        meta=tool.meta, connector_id=connector_id, mount_ref=mount_ref
    )


def _source_integration(
    source: McpSourceConfiguration,
) -> McpIntegrationMetadata | None:
    return source.integration if isinstance(source, McpHostSourceConfiguration) else None


def _validate_source_ids(sources: list[McpSourceConfiguration]) -> None:
    # A tool's binding and its collision messages are keyed by its source's id, so two sources
    # sharing one would route each other's calls.
    owners: dict[str, McpSourceConfiguration] = {}
    for source in sources:
        previous = owners.get(source.id)
        if previous is not None:
            raise ToolNameCollisionError(
                f"MCP sources {previous.name!r} and {source.name!r} share the id {source.id!r}; "
                "give each source its own id"
            )
        owners[source.id] = source


def _validate_route_catalog(
    tools: list[ProvidedToolDefinition], origins: dict[str, _ToolOrigin]
) -> None:
    owners: dict[str, ProvidedToolDefinition] = {}
    # Within-server disambiguation suffixes colliding tools per source, so also reject
    # different sources whose tools normalize to the same qualified name in a shared namespace.
    normalized_owners: dict[str, tuple[str, ProvidedToolDefinition]] = {}
    binding_ids: set[str] = set()
    for tool in tools:
        qualified_name = tool.key.qualified_name
        previous = owners.get(qualified_name)
        if previous is not None:
            raise ToolNameCollisionError(
                _collision_message(
                    previous,
                    tool,
                    origins,
                    f"tool {qualified_name!r}",
                    "give each source its own namespace",
                )
            )
        owners[qualified_name] = tool

        origin = origins[tool.binding.id]
        normalized_name = f"{tool.key.namespace}.{normalize_core_tool_identifier(origin.tool_name)}"
        previous_normalized = normalized_owners.get(normalized_name)
        if previous_normalized is not None:
            previous_source_id, previous_tool = previous_normalized
            if previous_source_id != origin.source_id:
                raise ToolNameCollisionError(
                    _collision_message(
                        previous_tool,
                        tool,
                        origins,
                        f"tool {normalized_name!r}",
                        "give each source its own namespace",
                    )
                )
        else:
            normalized_owners[normalized_name] = (origin.source_id, tool)

        if tool.binding.id in binding_ids:
            raise ValueError(f"duplicate MCP tool binding {tool.binding.id!r}")
        binding_ids.add(tool.binding.id)


def _validate_direct_model_access(
    tools: list[ProvidedToolDefinition], origins: dict[str, _ToolOrigin]
) -> None:
    direct_owners: dict[str, ProvidedToolDefinition] = {}
    for tool in tools:
        if tool.model_access not in {"direct", "both"}:
            continue
        direct_name = tool.direct_function_name
        previous = direct_owners.get(direct_name)
        if previous is not None:
            raise ToolNameCollisionError(
                _collision_message(
                    previous,
                    tool,
                    origins,
                    f"direct tool {direct_name!r}",
                    "give one source another name, or make one tool programmatic with "
                    "model_access or tool_model_access",
                )
            )
        direct_owners[direct_name] = tool


def _collision_message(
    previous: ProvidedToolDefinition,
    tool: ProvidedToolDefinition,
    origins: dict[str, _ToolOrigin],
    target: str,
    fix: str,
) -> str:
    first = origins[previous.binding.id]
    second = origins[tool.binding.id]
    # Two sources can share a display name, so only the ID tells them apart.
    if first.source_id == second.source_id:
        return (
            f"MCP source {second.source_name!r} has tools {first.tool_name!r} and "
            f"{second.tool_name!r} that both become {target}; "
            "disable one of them with disabled_tools"
        )
    return (
        f"MCP sources {first.source_name!r} and {second.source_name!r} both provide {target}; {fix}"
    )


def _mcp_tool_result_to_capability_result(
    result: McpToolCallResult,
) -> CapabilityInvocationResult:
    converted: CapabilityInvocationResult
    if isinstance(result, McpToolCallSucceeded):
        converted = ProvidedToolInvocationSucceeded(
            content=result.content,
            metadata=result.metadata,
            annotations=result.annotations,
            mocked=result.mocked,
            duration_ms=result.duration_ms,
        )
    else:
        assert isinstance(result, McpToolCallFailed)
        if result.fail_turn:
            return CapabilityInvocationFailed(
                error=core_protocol.ProtocolError(
                    code="tool_raised", message=result.message, retryable=False, details=None
                ),
                fail_turn=True,
                annotations=result.annotations,
                mocked=result.mocked,
            )
        converted = ProvidedToolInvocationFailed(
            error=core_protocol.ProtocolError(
                code="mcp_tool_execution_failed",
                message=result.message,
                retryable=False,
                details=None,
            ),
            content=result.content,
            annotations=result.annotations,
            mocked=result.mocked,
            duration_ms=result.duration_ms,
        )
    # An unset structured content stays unset, so Core and the public event read the text.
    if "structured_content" in result.model_fields_set:
        converted = converted.model_copy(update={"structured_content": result.structured_content})
        converted.model_fields_set.add("structured_content")
    return converted


__all__ = [
    "MCP_SOURCE_UNAVAILABLE_ERRORS",
    "McpAnswerRefusedError",
    "McpAnswerRefusal",
    "McpCapabilityHost",
    "McpCredentialRejectedError",
    "McpOAuthRequiredError",
    "McpCredentialUnavailableError",
    "McpProcessReleaser",
    "McpRequestTimeoutError",
    "McpServerUnreachableError",
    "McpSourceFailureReason",
    "McpSourceUnavailableError",
    "McpToolCallRequest",
    "PreparedMcpSources",
    "build_mcp_dynamic_capability_request",
    "McpSourceListing",
    "McpSourceStillUnavailableError",
    "known_mcp_listings",
    "mcp_failures_changed",
    "prepare_mcp_sources",
    "restore_mcp_callable_adapters",
    "unchanged_mcp_listings",
]
