"""
Task models for agent execution in the xpander.ai SDK.

This module defines the various data models related to task execution, status,
and inputs for agents within the xpander.ai platform.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict
from xpander_sdk.models.shared import (
    ExecutionTokens,
    OutputFormat,
    Tokens,
    XPanderSharedModel,
)
from xpander_sdk.models.principal import Principal
from xpander_sdk.models.user import User


class AgentExecutionStatus(str, Enum):
    """
    Enumeration of possible execution statuses for an agent task.

    Values:
        Pending: Task is pending execution.
        Executing: Task is currently executing.
        Paused: Task execution is paused.
        Error: Task encountered an error during execution.
        Failed: Task execution failed to complete successfully.
        Completed: Task execution completed successfully.
        Stopped: Task execution was stopped by the user.

    Example:
        >>> status = AgentExecutionStatus.Executing
        >>> print(status.value)  # "executing"
    """

    Pending = "pending"
    Executing = "executing"
    Paused = "paused"
    Error = "error"
    Failed = "failed"
    Completed = "completed"
    Stopped = "stopped"


class HumanInTheLoopRequest(BaseModel):
    """
    Model representing human-in-the-loop approval records for tasks.

    Attributes:
        wait_node_id (str): The id of the node that triggered this HITL.
    """

    wait_node_id: str


class AttachmentKind(str, Enum):
    """Coarse attachment class. MIRROR of xpander_dev_utils.models.executions.AttachmentKind - keep identical."""

    image = "image"
    pdf = "pdf"
    document = "document"
    text = "text"
    audio = "audio"
    video = "video"
    archive = "archive"
    unknown = "unknown"


class AttachmentRef(BaseModel):
    """Attachment metadata captured at upload. MIRROR of xpander_dev_utils.models.executions.AttachmentRef."""

    url: str
    name: Optional[str] = None
    mime: Optional[str] = None
    size: Optional[int] = None
    kind: Optional[AttachmentKind] = None
    sha256: Optional[str] = None
    expires_at: Optional[str] = (
        None  # ISO-8601; string keeps the wire dict JSON-trivial
    )
    source: Optional[str] = None
    # Derived text (STT/OCR) written back post-conversion so replays never reconvert.
    transcript: Optional[str] = None
    # The short link ``files`` carries for this upload once intake shortens it (display pairing only).
    short_url: Optional[str] = None


def resolve_attachments(
    attachments: Optional[List["AttachmentRef"]],
    files: Optional[List[str]],
) -> List["AttachmentRef"]:
    """Prefer explicit attachments; else synthesize a bare ref per URL (no network probe)."""
    if attachments:
        return list(attachments)
    return [AttachmentRef(url=u) for u in (files or [])]


def files_from_attachments(
    attachments: Optional[List["AttachmentRef"]],
    files: Optional[List[str]],
) -> List[str]:
    """The URL list for every legacy reader: from attachments when present, else the given files."""
    if attachments:
        return [a.url for a in attachments]
    return list(files or [])


class AgentExecutionInput(BaseModel):
    """
    Model representing input to agent task execution.

    Attributes:
        text (Optional[str]): Textual input for the agent task.
        files (Optional[List[str]]): List of file URLs to provide as input.
        attachments (Optional[List[AttachmentRef]]): Per-file metadata (mime/size/name/kind),
            carried alongside files (dual-accept). Consumers prefer this over re-sniffing files.
        user (Optional[User]): User details associated with task execution.
        principal (Optional[Principal]): Typed caller identity behind the task.

    Example:
        >>> input = AgentExecutionInput(text="Process data", files=["http://file.url"])
        >>> print(f"Input text: {input.text}")
    """

    text: Optional[str] = ""
    files: Optional[List[str]] = []
    attachments: Optional[List[AttachmentRef]] = []
    user: Optional[User] = None
    principal: Optional[Principal] = None
    # server-set: the MCP client this turn came through; the controller drops it from caller bodies
    via_client: Optional[str] = None

    def to_request_dict(self) -> dict:
        """Wire dict for task creation; principal/attachments ride only when set, keeping the legacy shape."""
        data = self.model_dump(
            mode="json"
        )  # enum kind -> plain string, so any JSON encoder is safe
        if data.get("principal") is None:
            data.pop("principal", None)
        data.pop("via_client", None)
        # Absent attachments keep the byte-identical legacy payload (and never reach a pre-mirror
        # receiver as an unknown field during the SDK-first rollout window).
        if not data.get("attachments"):
            data.pop("attachments", None)
        return data


class PendingECARequest(BaseModel):
    """
    Model for pending ECA (External Credential Authorization) requests.

    Attributes:
        connector_name (str): Name of the connector requesting authorization.
        auth_url (str): URL to initiate the authorization process.

    Example:
        >>> request = PendingECARequest(
        ...     connector_name="Google Drive",
        ...     auth_url="https://auth.example.com"
        ... )
        >>> print(f"Connector: {request.connector_name}")
    """

    connector_name: str
    auth_url: str


class PendingToolApproval(BaseModel):
    """A tool call the task holds for a person's approval, with the request id a decision names."""

    request_id: str
    tool_name: str
    tool_label: str = ""
    summary: Optional[str] = None
    gate_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    # an MCP server's question ("elicitation"): what it asks and the shape of the answer a decision sends as `content`
    kind: Optional[str] = None
    message: Optional[str] = None
    requested_schema: Optional[Dict[str, Any]] = None


class ToolApprovalDecisionResult(BaseModel):
    """The platform's answer to a decision on a held tool call, keeping any extra keys it adds."""

    model_config = ConfigDict(extra="allow")

    request_id: str
    approved: bool
    status: Optional[str] = None
    tool_label: str = ""
    conversation_id: Optional[str] = None
    resumed: Optional[bool] = None


class LocalTaskTest(BaseModel):
    """
    Model for testing tasks locally in the SDK.

    Attributes:
        input (AgentExecutionInput): The input for the task to be tested.
        agent_version (Optional[str]): Specific version of the agent for the test.
        output_format (Optional[OutputFormat]): Desired format of the output.
        output_schema (Optional[Dict]): Schema defining the structure of the output.

    Example:
        >>> test = LocalTaskTest(
        ...     input=AgentExecutionInput(text="Test input"),
        ...     agent_version="1.0"
        ... )
        >>> print(f"Agent Version: {test.agent_version}")
    """

    input: AgentExecutionInput
    agent_version: Optional[str] = None
    output_format: Optional[OutputFormat] = None
    output_schema: Optional[Dict] = None


class TaskReportRequest(XPanderSharedModel):
    id: Optional[str] = None
    input: Optional[str] = None
    llm_response: Optional[Any] = None
    tokens: Optional[Tokens] = None
    is_success: Optional[bool] = True
    result: Optional[str] = None
    duration: Optional[float] = 0
    used_tools: Optional[List[str]] = []


class ExecutionMetricsReport(XPanderSharedModel):
    execution_id: str
    source: str
    sub_executions: Optional[list[str]] = []
    memory_thread_id: str
    task: str
    triggered_by: Optional[str] = "N/A"
    skills: Optional[list[str]] = []
    status: str
    internal_status: Optional[str] = None
    duration: float
    ai_model: str
    worker: Optional[str] = None
    ai_employee_id: Optional[str] = None
    api_calls_made: Optional[List[Any]] = None
    result: Optional[str]
    llm_tokens: Optional[ExecutionTokens] = ExecutionTokens()
