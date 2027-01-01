from enum import Enum
from typing import Any, List, Optional

from pydantic import Field
from xpander_sdk.models.shared import XPanderSharedModel
from datetime import datetime


class TaskStatus(str, Enum):
    READY = "ready"
    RUNNING = "running"
    FAILED = "failed"
    DONE = "done"


class Task(XPanderSharedModel):
    id: str = Field(..., description="task id")
    title: str = Field(..., description="Short task title, max 120 chars")
    description: Optional[str] = Field(
        None, description="Optional short step description, max 120 chars"
    )
    status: TaskStatus = Field(..., description="Task status")
    created_at: datetime = Field(..., description="Creation timestamp (ISO 8601)")
    started_at: Optional[datetime] = Field(
        None, description="Start timestamp (ISO 8601)"
    )
    finished_at: Optional[datetime] = Field(
        None, description="Finish timestamp (ISO 8601)"
    )
    error: Optional[str] = Field(None, description="Error message if failed")
    parent_id: Optional[str] = Field(None, description="Parent task id if related")


class ToolCallRequestReasoning(XPanderSharedModel):
    title: Optional[str] = None
    description: Optional[str] = None


class ToolCallRequest(XPanderSharedModel):
    request_id: str
    operation_id: str
    tool_call_id: Optional[str] = None
    graph_node_id: Optional[str] = None
    tool_name: Optional[str] = None
    payload: Optional[Any] = None
    reasoning: Optional[ToolCallRequestReasoning] = None
    plan_task_id: Optional[str] = None
    parent_request_id: Optional[str] = None


class ToolCallResult(ToolCallRequest):
    operation_id: str
    tool_call_id: Optional[str] = None
    tool_name: Optional[str] = None
    payload: Optional[Any] = None
    result: Optional[Any] = None
    is_error: Optional[bool] = False
    # The approval a held call waits on, so the UI ties the decision to this exact row.
    approval_request_id: Optional[str] = None


class TaskUpdateEventType(str, Enum):
    # SSE-level handshake — emitted as the very first event on any
    # streaming response, before any persistence work runs server-side.
    # Lets the client switch UI state to "live" immediately instead of
    # waiting for `TaskCreated` (which is gated on persist + claim lock).
    Connected = "connected"

    # tasks
    TaskCreated = "task_created"
    TaskUpdated = "task_updated"
    TaskFinished = "task_finished"
    AguiStateSnapshot = "agui_state_snapshot"
    AguiStateDelta = "agui_state_delta"
    AguiRunError = "agui_run_error"

    # conversation turns on one task: a user message opens a turn,
    # the agent's answer (or a hold on a person) closes it
    TurnStarted = "turn_started"
    TurnFinished = "turn_finished"

    # streaming
    Chunk = "chunk"

    # MCP Auth
    AuthEvent = "auth_event"

    # tool calls
    ToolCallRequest = "tool_call_request"
    ToolCallResult = "tool_call_result"

    # multi agents
    SubAgentTrigger = "sub_agent_trigger"

    # reasoning
    Think = "think"
    Analyze = "analyze"

    # deep planning
    PlanUpdated = "plan_updated"

    # task compaction
    TaskCompactization = "task_compactization"

    # context window status (per-turn snapshot, delta-gated)
    ContextStatus = "context_status"

    # agent gateway
    AgentGatewayDecision = "agent_gateway_decision"

    # resident processes: the state of a long-lived harness process and the agent's own progress notes
    ProcessStateChanged = "process_state_changed"
    ProcessUpdate = "process_update"

    # interactive-chat queueing: run-state snapshot, queue depth changes
    GatewayRunState = "gateway_run_state"
    GatewayQueueUpdated = "gateway_queue_updated"
    # a steer reached this task's model at a tool-call boundary
    GatewaySteerApplied = "gateway_steer_applied"

    # omni gateway asks the user one or more questions, rendered as an
    # interactive card; the turn ends and resumes when answers are submitted
    AskUserQuestions = "ask_user_questions"

    # sub-task lifecycle mirrored onto the parent (gateway) stream
    SubTaskCreated = "sub_task_created"
    SubTaskUpdated = "sub_task_updated"
    SubTaskFinished = "sub_task_finished"

    # omni gateway offers to invite a teammate (admin/super-admin only),
    # rendered as an interactive card; the turn resumes once the user confirms
    InviteMember = "invite_member"
    # a member invite was sent, rendered as a confirmation chip
    MemberInvited = "member_invited"
    # omni gateway asks the user to provide one or more secrets a downstream
    # skill / custom code needs, rendered as an interactive card
    AskForSecret = "ask_for_secret"
    # secrets were saved, rendered as a confirmation chip (names only, no values)
    SecretSaved = "secret_saved"
    # an agent generated/updated a Live Surface; rendered as an in-chat preview card
    LiveSurfaceCreated = "live_surface_created"
    # an agent upserted an inline chat card (live-surface-styled manifest rendered
    # in the message flow, not openable); updates in place by card_id
    InlineCard = "inline_card"
    # omni gateway suggests adding a tool, and confirms when one was added
    SuggestTool = "suggest_tool"
    ToolAdded = "tool_added"
    # an admin-level change proposed to the user, and its resolution
    AdminChange = "admin_change"
    AdminChangeResolved = "admin_change_resolved"
    # an MCP server was registered for the organization
    McpRegistered = "mcp_registered"
    # a tool call waits on a person's approval, and the approval's outcome
    ToolApprovalRequested = "tool_approval_requested"
    ToolApprovalResolved = "tool_approval_resolved"
    # show the agent card in the live pane
    ShowAgentCard = "show_agent_card"
    # the client should refresh the named UI state
    UiRefresh = "ui_refresh"
    # a step or lifecycle change of the agent's browser session; data carries its browser_session_id
    Browser = "browser"
