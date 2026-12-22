"""Callback-backed capability execution with deterministic callback identities."""

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from datetime import timedelta
from enum import StrEnum
from typing import Annotated, Literal, NamedTuple, Protocol, Self, TypeGuard, cast

from pydantic import AliasChoices, BaseModel, Field, JsonValue, field_validator

from ...app_server.session.models.common import ToolKind
from ...app_server.session.models.configuration import ToolAnnotations
from ...core import protocol as core_protocol
from ..logging import get_logger
from ..model import RuntimeModel
from .callables import validate_capability_result
from .handlers import (
    BoundCapabilityHandler,
    CapabilityAbandonmentHandler,
    ResumableCapabilityHandler,
)
from .identifiers import normalize_core_tool_identifier
from .models import (
    MAX_KEPT_TOOL_FIELD_BYTES,
    CapabilityAbandonment,
    CapabilityInvocation,
    CapabilityInvocationFailed,
    CapabilityInvocationResult,
    HookInvocationBase,
    McpRemoteToolDefinition,
    MistralConnectorSourceSnapshot,
    PostAgentTurnHookAccept,
    PostAgentTurnHookReject,
    PostAgentTurnHookRetry,
    PostCompactionHookContinue,
    PostLlmCallHookAccept,
    PostLlmCallHookReject,
    PostLlmCallHookRetry,
    PostToolCallHookContinue,
    PreAgentTurnHookContinue,
    PreAgentTurnHookSkip,
    PreLlmCallHookContinue,
    PreLlmCallHookSkip,
    PreToolCallHookContinue,
    PreToolCallHookInvocation,
    PreToolCallHookSkip,
    ProvidedToolInvocationFailed,
    ProvidedToolInvocationSucceeded,
    SessionMaterialization,
    json_size,
)

logger = get_logger(__name__)


class ApprovalDecision(StrEnum):
    ALLOW_ONCE = "allow_once"
    ALLOW_SESSION = "allow_session"
    DENY = "deny"


class ApprovalDenial(RuntimeModel):
    """A deny answer that says why. A deny without a reason is ``ApprovalDecision.DENY``.

    A blank reason is refused, since it would replace the Runtime's denial text with
    nothing readable.
    """

    type: Literal["approval_denial"] = "approval_denial"
    reason: Annotated[str, Field(min_length=1)]
    """The text the model sees as the denied call's result and error message."""

    @field_validator("reason")
    @classmethod
    def _refuse_blank_reason(cls, reason: str) -> str:
        if not reason.strip():
            raise ValueError("an approval denial reason must not be blank")
        return reason


class ApprovalCallbackInvocation(RuntimeModel):
    """Persistable Runtime description of a Core tool approval request.

    The Core grant key stays in Runtime state and is intentionally excluded.
    """

    type: Literal["approval"] = "approval"
    turn_id: str
    tool_call_id: str
    tool_id: str
    name: str
    input: dict[str, JsonValue]

    @classmethod
    def from_action(cls, action: core_protocol.ApprovalAction) -> Self:
        return cls(
            turn_id=action.turn_id,
            tool_call_id=action.call_id,
            tool_id=action.tool_id,
            name=action.display_name,
            input=action.input,
        )


class SignInSource(RuntimeModel):
    """One source a sign-in asks for: a connector now, an MCP server later."""

    type: Literal["connector"]
    id: str
    name: str
    """Display name; the id when the Runtime knows no name."""
    mode: Literal["connect", "reconnect"] = "connect"
    """``reconnect`` when the source looks signed in: its credentials stopped working."""


class SignInCallbackInvocation(RuntimeModel):
    """A ``builtin.auth.request_sign_in`` call waiting for the user's answer.

    Published as the ``auth`` Session callback. Every source is one the Session can sign in to.
    """

    type: Literal["sign_in"] = "sign_in"
    action_id: str
    turn_id: str
    tool_call_id: str
    sources: Annotated[list[SignInSource], Field(min_length=1)]


class SignInAnswer(RuntimeModel):
    """The answer to a sign-in: the ids of the sources connected and denied.

    Each source the sign-in asks for is in one of the two lists.
    """

    type: Literal["sign_in"] = "sign_in"
    connected: list[str] = Field(default_factory=list)
    denied: list[str] = Field(default_factory=list)
    next_steps: str = ""


class _AuthResult(BaseModel):
    """A sign-in's answer as a client sends it: an ``AuthResult`` (``connected``, ``denied``,
    ``nextSteps``).

    Clients and integrations that answered the provided sign-in tool still
    answer with its result names (``connectedConnectorIds``, ``deniedConnectorIds``), so both
    are read, as before Core declared the sign-in. Other fields are ignored, as in
    ``AuthResult``.
    """

    # TODO: read only the AuthResult names once every client answers with them.
    connected: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("connected", "connectedConnectorIds"),
    )
    denied: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("denied", "deniedConnectorIds"),
    )
    next_steps: str = Field(default="", validation_alias=AliasChoices("nextSteps", "next_steps"))


def read_sign_in_answer(output: object) -> SignInAnswer:
    """Read a client's answer to a sign-in: an ``AuthResult``, or the old result names.

    Raises:
        pydantic.ValidationError: The output is not an ``AuthResult`` object.
    """

    answer = _AuthResult.model_validate(output)
    return SignInAnswer(
        connected=list(answer.connected),
        denied=list(answer.denied),
        next_steps=answer.next_steps,
    )


# Request payloads supported by the durable callback port.
type CallbackInvocation = Annotated[
    CapabilityInvocation | ApprovalCallbackInvocation | SignInCallbackInvocation,
    Field(discriminator="type"),
]

type CallbackInvocationResult = (
    CapabilityInvocationResult | ApprovalDecision | ApprovalDenial | SignInAnswer
)


class CapabilityCallbackOpenRequest(RuntimeModel):
    """Callback identity and invocation before the control plane commits a deadline."""

    callback_id: str
    invocation: CallbackInvocation


class CallbackTool(RuntimeModel):
    """What the Runtime knows about the tool an approval callback asks about.

    ``kind`` is always known. The other parts stay ``None`` when unknown: built-in tools
    have no description or schema on this side of Core.
    """

    kind: ToolKind
    description: str | None = None
    input_schema: dict[str, JsonValue] | None = None
    output_schema: dict[str, JsonValue] | None = None
    annotations: ToolAnnotations | None = None
    definition: dict[str, JsonValue] | None = None
    """The whole tool as its MCP server or connector listed it, by MCP's field names; None for
    the other tools."""
    source: str | None = None
    """The MCP server or connector that lists the tool, by name; None for the other tools."""


type CallbackToolDescriber = Callable[[str], CallbackTool]
"""Describe a tool by its stable id, e.g. ``file_system.bash`` or ``github.create_issue``."""


class DescribedCallbackOpenRequest(CapabilityCallbackOpenRequest):
    """An approval open request with the tool it asks about.

    The tool only enriches the public callback. Hosts keep the plain request, so the
    persisted callback state does not change.
    """

    tool: CallbackTool

    def without_tool(self) -> CapabilityCallbackOpenRequest:
        return CapabilityCallbackOpenRequest(
            callback_id=self.callback_id,
            invocation=self.invocation,
        )


class CapabilityCallbackRequest(CapabilityCallbackOpenRequest):
    """One idempotently opened callback wait owned by a Session Control Plane."""

    deadline_unix_ms: int


class CapabilityCallbackResult(RuntimeModel):
    """The first terminal result accepted for one callback identity."""

    callback_id: str
    result: CallbackInvocationResult


class AcceptedCallback(NamedTuple):
    """A callback request and the result accepted for it."""

    request: CapabilityCallbackRequest
    result: CapabilityCallbackResult


class CapabilityCallbackTimedOutError(Exception):
    """The callback deadline elapsed without an accepted result."""


class CapabilityCallbackClosedError(Exception):
    """The callback was semantically closed before it produced a result."""


class CapabilityCallbackPort(Protocol):
    """Durably open, wait for, and close callback state outside Session Runtime."""

    def get_request(self, callback_id: str) -> CapabilityCallbackRequest | None: ...

    async def open(
        self,
        request: CapabilityCallbackOpenRequest,
        *,
        timeout_ms: int,
    ) -> CapabilityCallbackRequest:
        """Open once or return the callback already committed under this identity."""

        ...

    async def wait_for_result(
        self,
        callback_id: str,
        *,
        deadline_unix_ms: int,
    ) -> CapabilityCallbackResult: ...

    async def close(self, callback_id: str) -> None: ...

    def accepted_results(self, turn_id: str) -> list[AcceptedCallback]:
        """The Turn's callbacks that have an accepted result, read or not by their waiter.

        A failure result counts once accepted; a timeout or withdrawal with no accepted result
        does not. Results stay until `retain_turns` drops their Turn, in this store only: a Local
        Session reopened in a new process, or a Workflow's Continue-As-New, starts empty.
        """
        ...

    def retain_turns(self, turn_ids: frozenset[str]) -> None:
        """Discard live callback bookkeeping no committed work can consume again."""
        ...


class CapabilityCallbackAdapter(Protocol):
    """Customize callback request mapping and result handling for one callback route."""

    async def build_callback_invocation(
        self,
        invocation: CapabilityInvocation,
    ) -> CapabilityInvocation | CapabilityInvocationResult: ...

    async def handle_callback_result(
        self,
        invocation: CapabilityInvocation,
        result: CapabilityInvocationResult,
    ) -> CapabilityInvocationResult: ...


class IdentityCapabilityCallbackAdapter(CapabilityCallbackAdapter):
    """Use the Runtime invocation and callback result without transformation."""

    async def build_callback_invocation(
        self,
        invocation: CapabilityInvocation,
    ) -> CapabilityInvocation:
        return invocation

    async def handle_callback_result(
        self,
        invocation: CapabilityInvocation,
        result: CapabilityInvocationResult,
    ) -> CapabilityInvocationResult:
        del invocation
        return result


# What the model reads for a call no one answered: what it can still do, not which callback expired.
_UNANSWERED_IN_TIME = (
    "No answer arrived in time, so this call has no result: nothing it asked was answered, "
    "chosen or approved. Do not act on anything it asked about. If you still need the answer, "
    "ask again in your final message."
)


class CallbackBoundCapabilityHandler(
    BoundCapabilityHandler, CapabilityAbandonmentHandler, ResumableCapabilityHandler
):
    """Translate one capability invocation into a durable callback wait."""

    @property
    def resumes_restored_calls(self) -> bool:
        # The client runs the call, and the callback ID derives from the Action: a restored
        # Session opens the same callback again.
        return True

    def __init__(
        self,
        callback_port: CapabilityCallbackPort,
        *,
        timeout: timedelta,
        describe_tool: CallbackToolDescriber,
        adapter: CapabilityCallbackAdapter | None = None,
    ) -> None:
        if timeout.total_seconds() <= 0:
            raise ValueError("capability callback timeout must be positive")
        self._callback_port = callback_port
        self._timeout_ms = int(timeout.total_seconds() * 1000)
        self._adapter = adapter or IdentityCapabilityCallbackAdapter()
        self._describe_tool = describe_tool

    async def invoke(
        self,
        invocation: CapabilityInvocation,
    ) -> CapabilityInvocationResult:
        callback_id = build_capability_callback_id(invocation)
        callback_invocation = await self._adapter.build_callback_invocation(invocation)
        if _is_capability_invocation_result(callback_invocation):
            return callback_invocation
        callback_invocation = cast(CapabilityInvocation, callback_invocation)
        proposed = self._build_open_request(callback_id, callback_invocation)
        opened = await self._callback_port.open(
            proposed,
            timeout_ms=self._timeout_ms,
        )
        if opened.callback_id != callback_id:
            return await self._adapter.handle_callback_result(
                invocation,
                _callback_contract_failure(
                    f"Callback port opened {opened.callback_id!r}, expected {callback_id!r}"
                ),
            )
        try:
            response = await self._callback_port.wait_for_result(
                callback_id,
                deadline_unix_ms=opened.deadline_unix_ms,
            )
        except CapabilityCallbackTimedOutError:
            return await self._adapter.handle_callback_result(
                invocation,
                CapabilityInvocationFailed(
                    error=core_protocol.ProtocolError(
                        code="capability_callback_timeout",
                        message=_UNANSWERED_IN_TIME,
                        retryable=False,
                        details=None,
                    )
                ),
            )
        except CapabilityCallbackClosedError:
            return await self._adapter.handle_callback_result(
                invocation,
                CapabilityInvocationFailed(
                    error=core_protocol.ProtocolError(
                        code="capability_callback_closed",
                        message=f"Capability callback {callback_id!r} was closed",
                        retryable=False,
                        details=None,
                    )
                ),
            )
        if response.callback_id != callback_id:
            return await self._adapter.handle_callback_result(
                invocation,
                _callback_contract_failure(
                    f"Callback port returned {response.callback_id!r}, expected {callback_id!r}"
                ),
            )
        return await self._adapter.handle_callback_result(
            invocation,
            validate_capability_result(response.result),
        )

    async def abandon(self, abandonment: CapabilityAbandonment) -> None:
        await self._callback_port.close(build_abandonment_callback_id(abandonment))

    def _build_open_request(
        self,
        callback_id: str,
        invocation: CapabilityInvocation,
    ) -> CapabilityCallbackOpenRequest:
        # A pre-tool-call Hook callback asks the client to approve the call.
        if not isinstance(invocation, PreToolCallHookInvocation):
            return CapabilityCallbackOpenRequest(callback_id=callback_id, invocation=invocation)
        return DescribedCallbackOpenRequest(
            callback_id=callback_id,
            invocation=invocation,
            tool=self._describe_tool(hook_tool_id(invocation.tool_call)),
        )


def describe_callback_tool(
    materializations: Sequence[SessionMaterialization],
    tool_id: str,
) -> CallbackTool:
    """Describe a tool by its stable id from the first capability revision that has it.

    Built-ins in always-reserved namespaces come first so no caller can shadow them.
    For unreserved namespaces (deprecated `subagent` and conditional `sessions`), a listed
    tool or an owned namespace comes before the built-ins: while the session tools are
    disabled, Core leaves `sessions` to the caller, so a caller's `sessions.list` (including
    a plugin's or one dropped by a later refresh) is not the built-in. A namespace keeps one
    source for the whole Session, and every revision keeps the owners of the earlier ones.

    Raises:
        LookupError: The tool is not a built-in and its namespace has no owner in the
            revisions. Every provided tool's namespace has one, so this is a Runtime bug;
            the tool gets no made-up kind.
    """
    # Keep precedence in lockstep with tool_kind_from_revisions and tool_kinds_from_revisions.
    namespace = tool_id.partition(".")[0]
    if (
        namespace in core_protocol.ALWAYS_RESERVED_TOOL_NAMESPACES
        and tool_id in core_protocol.RUNTIME_BUILTIN_TOOL_NAMES
    ):
        return CallbackTool(kind="builtin")
    for materialization in materializations:
        for group in materialization.core_capabilities.tool_groups:
            for tool in group.tools:
                if f"{group.name}.{tool.name}" != tool_id:
                    continue
                route = materialization.provided_tool_route(group.name, tool.name)
                listed = (
                    materialization.listed_mcp_tool(route.binding) if route is not None else None
                )
                source, listed_tool = listed if listed is not None else (None, None)
                return CallbackTool(
                    kind=namespace_kind(materialization, group.name),
                    description=tool.description or None,
                    input_schema=_object_schema(tool.input_schema),
                    output_schema=_object_schema(tool.output_schema),
                    annotations=route.declared_annotations if route is not None else None,
                    definition=(
                        _approval_definition(listed_tool) if listed_tool is not None else None
                    ),
                    source=source.name if source is not None else None,
                )
    for materialization in materializations:
        if namespace in materialization.namespace_owners:
            return CallbackTool(kind=namespace_kind(materialization, namespace))
    if tool_id in core_protocol.RUNTIME_BUILTIN_TOOL_NAMES:
        return CallbackTool(kind="builtin")
    raise LookupError(f"no capability revision has an owner for the tool {tool_id!r}")


def _approval_definition(tool: McpRemoteToolDefinition) -> dict[str, JsonValue]:
    """The listed tool an approval sends: its ``_meta``, which the snapshot keeps whole because MCP
    apps read it, is left out when it is over the size kept for the other listed fields."""
    exclude: set[str] = set()
    if tool.meta is not None and (size := json_size(tool.meta)) > MAX_KEPT_TOOL_FIELD_BYTES:
        exclude.add("meta")
        logger.warning(
            "mcp_tool_meta_left_out_of_approval",
            tool=tool.name,
            size=size,
            limit=MAX_KEPT_TOOL_FIELD_BYTES,
        )
    return tool.model_dump(mode="json", by_alias=True, exclude_none=True, exclude=exclude)


def _ordered_materializations(
    materializations: Mapping[int, SessionMaterialization],
    *,
    active_revision: int,
    call_revision: int,
) -> list[SessionMaterialization]:
    revisions = sorted(
        materializations,
        key=lambda revision: (
            revision != call_revision,
            revision != active_revision,
            -revision,
        ),
    )
    return [materializations[revision] for revision in revisions]


def describe_tool_from_revisions(
    materializations: Mapping[int, SessionMaterialization],
    *,
    active_revision: int,
    call_revision: int,
    tool_id: str,
) -> CallbackTool:
    """Describe a tool from the call's capability revision, else the active one, else the
    newest that has it.

    A refresh can land before an approval opens: the approval still describes the tool as
    the call saw it. A call made just before a refresh can name a tool the active revision
    dropped.
    """

    return describe_callback_tool(
        _ordered_materializations(
            materializations, active_revision=active_revision, call_revision=call_revision
        ),
        tool_id,
    )


def tool_kind_from_revisions(
    materializations: Mapping[int, SessionMaterialization],
    *,
    active_revision: int,
    call_revision: int,
    tool_id: str,
) -> ToolKind:
    """Return a tool's kind with the same revision and ownership precedence as
    `describe_tool_from_revisions`, without building an approval description."""

    # Keep precedence in lockstep with describe_callback_tool and tool_kinds_from_revisions.
    namespace, sep, tool_name = tool_id.partition(".")
    if (
        namespace in core_protocol.ALWAYS_RESERVED_TOOL_NAMESPACES
        and tool_id in core_protocol.RUNTIME_BUILTIN_TOOL_NAMES
    ):
        return "builtin"
    ordered = _ordered_materializations(
        materializations, active_revision=active_revision, call_revision=call_revision
    )
    if sep:
        for materialization in ordered:
            for group in materialization.core_capabilities.tool_groups:
                if group.name == namespace and any(tool.name == tool_name for tool in group.tools):
                    return namespace_kind(materialization, group.name)
    for materialization in ordered:
        if namespace in materialization.namespace_owners:
            return namespace_kind(materialization, namespace)
    if tool_id in core_protocol.RUNTIME_BUILTIN_TOOL_NAMES:
        return "builtin"
    raise LookupError(f"no capability revision has an owner for the tool {tool_id!r}")


def tool_kinds_from_revisions(
    materializations: Mapping[int, SessionMaterialization],
    *,
    active_revision: int,
    call_revision: int,
    tool_ids: Iterable[str],
) -> dict[str, ToolKind]:
    """Resolve kinds for a batch of tool ids with the same precedence as
    `describe_tool_from_revisions`, sharing per-call revision indices."""

    # Keep precedence in lockstep with describe_callback_tool and tool_kind_from_revisions.
    resolved: dict[str, ToolKind] = {}
    pending: list[tuple[str, str, str, str]] = []
    seen: set[str] = set()
    wanted_namespaces: set[str] = set()
    for tool_id in tool_ids:
        if tool_id in seen:
            continue
        seen.add(tool_id)
        namespace, sep, tool_name = tool_id.partition(".")
        if (
            namespace in core_protocol.ALWAYS_RESERVED_TOOL_NAMESPACES
            and tool_id in core_protocol.RUNTIME_BUILTIN_TOOL_NAMES
        ):
            resolved[tool_id] = "builtin"
            continue
        pending.append((tool_id, namespace, sep, tool_name))
        if sep:
            wanted_namespaces.add(namespace)
    if not pending:
        return resolved

    ordered = _ordered_materializations(
        materializations, active_revision=active_revision, call_revision=call_revision
    )
    revision_count = len(ordered)
    connectors_by_rev: list[set[str] | None] = [None] * revision_count
    ns_kinds_by_rev: list[dict[str, ToolKind]] = [{} for _ in range(revision_count)]
    listed_by_rev: list[dict[str, set[str]] | None] = [None] * revision_count

    def kind_for(rev_idx: int, namespace: str) -> ToolKind:
        cached = ns_kinds_by_rev[rev_idx].get(namespace)
        if cached is not None:
            return cached
        mat = ordered[rev_idx]
        kind = mat.namespace_kinds.get(namespace)
        if kind is None:
            connectors = connectors_by_rev[rev_idx]
            if connectors is None:
                connectors = _connector_namespaces(mat)
                connectors_by_rev[rev_idx] = connectors
            kind = _namespace_kind_with_connectors(mat, namespace, connectors)
        ns_kinds_by_rev[rev_idx][namespace] = kind
        return kind

    def listed_tools(rev_idx: int) -> dict[str, set[str]]:
        listed = listed_by_rev[rev_idx]
        if listed is None:
            listed = {}
            for group in ordered[rev_idx].core_capabilities.tool_groups:
                if group.name in wanted_namespaces:
                    listed.setdefault(group.name, set()).update(tool.name for tool in group.tools)
            listed_by_rev[rev_idx] = listed
        return listed

    for tool_id, namespace, sep, tool_name in pending:
        kind: ToolKind | None = None
        if sep:
            for rev_idx in range(revision_count):
                if tool_name in listed_tools(rev_idx).get(namespace, ()):
                    kind = kind_for(rev_idx, namespace)
                    break
        if kind is None:
            for rev_idx, mat in enumerate(ordered):
                if namespace in mat.namespace_owners:
                    kind = kind_for(rev_idx, namespace)
                    break
        if kind is None:
            if tool_id in core_protocol.RUNTIME_BUILTIN_TOOL_NAMES:
                kind = "builtin"
            else:
                raise LookupError(f"no capability revision has an owner for the tool {tool_id!r}")
        resolved[tool_id] = kind
    return resolved


def _object_schema(schema: core_protocol.JsonSchema | None) -> dict[str, JsonValue] | None:
    # The Session Protocol carries object schemas only; a boolean schema says nothing
    # an approver can use.
    return dict(schema) if isinstance(schema, dict) else None


def hook_tool_id(call: core_protocol.HookToolCall) -> str:
    """The stable id of the tool behind a Hook tool call, as Core names it in approvals."""

    if isinstance(call.call, core_protocol.ProvidedToolCall):
        return f"{call.call.group_name}.{call.call.tool_name}"
    return call.call.name


def _connector_namespaces(materialization: SessionMaterialization) -> set[str]:
    """The tool groups of the signed-in Mistral connectors of one capability revision.

    A signed-in connector serves its tools through an MCP source, so their namespace owner
    names the MCP transport; the connector snapshot still says which sources are connectors.
    """

    return {
        normalize_core_tool_identifier(connector.mcp_source.namespace)
        for snapshot in materialization.source_snapshots
        if isinstance(snapshot, MistralConnectorSourceSnapshot)
        for connector in snapshot.connectors
        if connector.mcp_source is not None
    }


def namespace_kind(materialization: SessionMaterialization, namespace: str) -> ToolKind:
    """The kind of a tool namespace in one revision: the kind it keeps for a namespace it no
    longer serves, else the kind its sources give.

    Raises:
        LookupError: The namespace has no owner in this revision.
    """

    kind = materialization.namespace_kinds.get(namespace)
    if kind is not None:
        return kind
    return _namespace_kind_from_sources(materialization, namespace)


def _namespace_kind_from_sources(
    materialization: SessionMaterialization, namespace: str
) -> ToolKind:
    """The kind of a tool namespace from the owner and the source snapshots of one revision.

    Raises:
        LookupError: The namespace has no owner in this revision.
    """

    return _namespace_kind_with_connectors(
        materialization, namespace, _connector_namespaces(materialization)
    )


def _namespace_kind_with_connectors(
    materialization: SessionMaterialization,
    namespace: str,
    connector_namespaces: Collection[str],
) -> ToolKind:
    if namespace in connector_namespaces:
        return "connector"
    owner = materialization.namespace_owners.get(namespace)
    if owner is None:
        raise LookupError(f"tool namespace {namespace!r} has no owner")
    if owner.type != "direct":
        # Every other owner is an MCP transport.
        return "mcp"
    if owner.key == "client":
        return "client"
    if owner.key == "mistral_connectors":
        return "connector"
    # A Runtime capability plugin that serves its own tools.
    return "plugin"


def build_capability_callback_id(invocation: CapabilityInvocation) -> str:
    """Derive the stable callback identity from Action and Hook binding identity."""

    if isinstance(invocation, HookInvocationBase):
        return f"{invocation.action_id}:{invocation.binding_id}"
    return invocation.action_id


def build_abandonment_callback_id(abandonment: CapabilityAbandonment) -> str:
    if abandonment.type == "hook":
        return f"{abandonment.action_id}:{abandonment.binding_id}"
    return abandonment.action_id


def _callback_contract_failure(message: str) -> CapabilityInvocationFailed:
    return CapabilityInvocationFailed(
        error=core_protocol.ProtocolError(
            code="capability_contract_error",
            message=message,
            retryable=False,
            details=None,
        )
    )


def _is_capability_invocation_result(value: object) -> TypeGuard[CapabilityInvocationResult]:
    return isinstance(
        value,
        (
            ProvidedToolInvocationSucceeded,
            ProvidedToolInvocationFailed,
            CapabilityInvocationFailed,
            PreAgentTurnHookContinue,
            PreAgentTurnHookSkip,
            PreLlmCallHookContinue,
            PreLlmCallHookSkip,
            PostCompactionHookContinue,
            PostLlmCallHookAccept,
            PostLlmCallHookRetry,
            PostLlmCallHookReject,
            PostAgentTurnHookAccept,
            PostAgentTurnHookRetry,
            PostAgentTurnHookReject,
            PreToolCallHookContinue,
            PreToolCallHookSkip,
            PostToolCallHookContinue,
        ),
    )


__all__ = [
    "ApprovalCallbackInvocation",
    "ApprovalDecision",
    "ApprovalDenial",
    "CallbackBoundCapabilityHandler",
    "CallbackInvocation",
    "AcceptedCallback",
    "CallbackInvocationResult",
    "CallbackTool",
    "CallbackToolDescriber",
    "CapabilityCallbackAdapter",
    "CapabilityCallbackClosedError",
    "CapabilityCallbackOpenRequest",
    "CapabilityCallbackPort",
    "CapabilityCallbackRequest",
    "CapabilityCallbackResult",
    "CapabilityCallbackTimedOutError",
    "DescribedCallbackOpenRequest",
    "IdentityCapabilityCallbackAdapter",
    "SignInAnswer",
    "SignInCallbackInvocation",
    "SignInSource",
    "build_capability_callback_id",
    "describe_callback_tool",
    "describe_tool_from_revisions",
    "hook_tool_id",
    "tool_kind_from_revisions",
    "tool_kinds_from_revisions",
]
