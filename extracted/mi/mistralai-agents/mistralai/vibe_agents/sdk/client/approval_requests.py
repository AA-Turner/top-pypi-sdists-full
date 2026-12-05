"""Approval requests: the tool call that an approval is for, as a handler and a turn's record get it."""

from __future__ import annotations

import types
from collections.abc import Iterable, Mapping
from typing import Any, Literal, cast, get_args

from pydantic import BaseModel, ConfigDict, JsonValue, ValidationError

from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe_agents.sdk.authoring.errors import SdkError, UnsupportedAgentFeatureError
from mistralai.vibe_agents.sdk.authoring.tool import ClientTool, ClientToolDefinition, PythonTool
from mistralai.vibe_agents.sdk.authoring.tool_definition import ToolAnnotations, ToolDefinition
from mistralai.vibe_agents.sdk.client.unknown_values import UnknownValue, read_value

__all__ = [
    "NO_TOOLS",
    "ApprovalRequest",
    "ApprovalTool",
    "ApprovalToolKind",
    "approval_request",
    "approval_tool",
    "tools_by_id",
]


type _Tool = PythonTool[..., Any] | ClientTool[..., Any] | ClientToolDefinition[Any]

type ApprovalToolKind = Literal["builtin", "client", "mcp", "connector", "plugin"]

_KINDS: frozenset[str] = frozenset(get_args(ApprovalToolKind.__value__))
# The MCP names of the fields and hints a tool definition models.
_FIELDS = frozenset(str(field.validation_alias) for field in ToolDefinition.model_fields.values())
_HINTS = frozenset(str(field.alias) for field in ToolAnnotations.model_fields.values())


class ApprovalTool(BaseModel):
    """The tool that an approval is for.

    Decide on ``id``, never on ``name``: ``name`` changes with how the model called the tool. A hint
    the tool does not declare in ``annotations`` takes MCP's default, which assumes the worst.
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    id: str
    """The tool's stable ID, the one permission rules use, such as ``"file_system.bash"``,
    ``"client.open_case"``, ``"billing.charge"`` or ``"github.create_issue"``."""
    name: str
    """The name the model called, which changes with how it called the tool: ``deploy_service``
    directly, ``tools.client.deploy_service`` from ``run_typescript``."""
    kind: ApprovalToolKind | UnknownValue
    """Where the tool comes from: ``"builtin"`` for the agent's built-in tools, ``"client"`` for the agent's
    ``@agents.tool`` and client tools, ``"mcp"`` for an MCP server's, ``"connector"`` for a Mistral
    connector's, ``"plugin"`` for any other, or an :class:`UnknownValue` for a kind added after your SDK version."""
    description: str | None = None
    """The tool's description, as the model reads it; ``None`` for builtins."""
    input_schema: dict[str, JsonValue] | None = None
    """The JSON Schema of the tool's input, as the model reads it; ``None`` for builtins."""
    output_schema: dict[str, JsonValue] | None = None
    """The JSON Schema of the tool's output; ``None`` for builtins and for a tool that declares none."""
    definition: _Tool | ToolDefinition | None = None
    """The tool's definition. For a tool of the agent or of one of its subagents, the tool object the
    agent was given, such as the one ``@agents.tool`` returned; ``None`` on a session handle that does not
    hold the agent's tools. For an MCP server's or a connector's tool, an ``agents.ToolDefinition`` of the
    whole tool as the server listed it, such as its ``title``, ``annotations``, ``output_schema`` and
    ``meta``, with the server's name as ``source``, with or without the agent. ``None`` for the other tools. Every
    definition has ``display_title``, the tool's name to show people."""
    annotations: ToolAnnotations = ToolAnnotations()
    """The hints the tool declares, such as ``read_only_hint``: those of ``annotations=`` on
    ``@agents.tool``, ``agents.PythonTool`` and ``agents.client_tool``, and those an MCP server or a
    connector declares for its tool. The approval carries them, so every approver reads the
    same ones, with or without the agent. A hint the tool does not declare takes MCP's default, which
    assumes the worst: a policy that allows only read-only tools allows a tool only if it declares
    ``read_only_hint=True``."""


class ApprovalRequest(BaseModel):
    """A tool call that waits for an approval. The IDs are in the handler's ``ctx``.

    A hook's approval cannot be allowed for the session. Answer it with ``AllowApproval()``, once.
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    tool: ApprovalTool
    """The tool the call is for."""
    hook: str | None = None
    """The name of the ``pre_tool_call`` hook that asked for the approval, or ``None`` when the agent's
    permission policy asked."""
    title: str
    """The question to show a person, such as ``"Allow bash?"``."""
    input: JsonValue = None
    """The arguments of the call: the model's, or the ones a ``pre_tool_call`` hook set."""


# A handle made without the agent has no tool objects.
NO_TOOLS: Mapping[str, _Tool] = types.MappingProxyType({})


def tools_by_id(tools: Iterable[_Tool]) -> Mapping[str, _Tool]:
    """``tools`` by the ID the host gives a tool, ``<namespace>.<name>``. A tool ID that two
    different objects share has no tool object."""
    by_id: dict[str, _Tool | None] = {}
    for tool in tools:
        tool_id = _tool_id(tool)
        by_id[tool_id] = tool if by_id.get(tool_id, tool) is tool else None
    return {tool_id: tool for tool_id, tool in by_id.items() if tool is not None}


def approval_request(callback: harness_session.ApprovalCallback, tools: Mapping[str, _Tool]) -> ApprovalRequest:
    """The request of ``callback``, with its tool object from ``tools`` by tool ID."""
    return ApprovalRequest(
        tool=approval_tool(callback, tools), hook=callback.hook, title=callback.title, input=callback.input
    )


def approval_tool(callback: harness_session.ApprovalCallback, tools: Mapping[str, _Tool]) -> ApprovalTool:
    """The tool of ``callback``, with its tool object from ``tools`` by tool ID."""
    tool_id = callback.tool_id or callback.name or ""
    name = callback.name or tool_id
    return ApprovalTool(
        id=tool_id,
        name=name,
        kind=_tool_kind(callback.tool_kind, tool_id),
        description=callback.tool_description,
        input_schema=callback.input_schema,
        output_schema=callback.output_schema,
        definition=_definition(callback, tools.get(tool_id)),
        annotations=_annotations(callback.tool_annotations),
    )


def _definition(callback: harness_session.ApprovalCallback, tool: _Tool | None) -> _Tool | ToolDefinition | None:
    """The agent's own tool object, else the definition of the tool the host sent, if any."""
    if tool is not None or callback.tool_definition is None:
        return tool
    try:
        listed = ToolDefinition.model_validate(
            _without_nulls(callback.tool_definition), by_alias=True, extra="allow", strict=True
        )
    except ValidationError:
        # A tool the host sends with no name or with a value MCP does not allow, such as a hint
        # that is not a boolean: the approval goes on, without a definition.
        return None
    return listed.model_copy(update={"source": callback.tool_source})


def _without_nulls(listed: Mapping[str, JsonValue]) -> dict[str, JsonValue]:
    """``listed`` without the MCP fields and hints it sends as null. The host writes what the server
    did not declare as null, and a null field takes its default, as an absent one does."""
    declared = {key: value for key, value in listed.items() if not (key in _FIELDS and value is None)}
    annotations = declared.get("annotations")
    if isinstance(annotations, dict):
        declared["annotations"] = {
            key: value for key, value in annotations.items() if not (key in _HINTS and value is None)
        }
    return declared


def _annotations(declared: harness_session.ToolAnnotations | None) -> ToolAnnotations:
    """The hints of an approval: those the host sent, and MCP's default for each one it did not."""
    if declared is None:
        return ToolAnnotations()
    return ToolAnnotations(**declared.model_dump(by_alias=False, exclude_none=True))


def _tool_kind(
    host_kind: harness_session.ToolKind | harness_session.UnknownValue | None, tool_id: str
) -> ApprovalToolKind | UnknownValue:
    """The kind the host sent. The host sends one on every approval; the SDK does not guess one."""
    if host_kind is None:
        # Only an Agent deployed with an older SDK version sends an approval without a kind.
        raise UnsupportedAgentFeatureError(
            "approval_tool_kind",
            f"the host sent an approval for {tool_id!r} without the tool's kind; "
            "deploy the Agent again with this SDK version",
        )
    if isinstance(host_kind, harness_session.UnknownValue):
        return read_value(host_kind, "ApprovalTool.kind")
    if host_kind not in _KINDS:
        # A kind of the Session API that no approval has, such as "local".
        raise SdkError(
            f"The host sent an approval for {tool_id!r} with the tool kind {host_kind!r}, which approvals do not have"
        )
    return cast(ApprovalToolKind, host_kind)


def _tool_id(tool: _Tool) -> str:
    # A tool that names no namespace is in "client", the namespace a tool has by default.
    return f"{getattr(tool, 'namespace', 'client')}.{tool.name}"
