"""Models for orchestration workflows and node definitions.

This module provides data models for building and managing orchestration workflows,
including various node types, execution strategies, and control flow conditions.
"""

from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Set, Tuple, Union
from uuid import UUID, uuid4

from pydantic import Field, ValidationError, field_validator, model_validator

from xpander_sdk.models.generic import (
    LLMCredentials,
    LLMCredentialsKeyType,
    LLMModelProvider,
)
from xpander_sdk.models.shared import OutputFormat
from xpander_sdk.models.notifications import NotificationDetails
from xpander_sdk.models.shared import XPanderSharedModel


class OrchestrationNodeType(str, Enum):
    """Types of nodes available in an orchestration workflow.

    Attributes:
        CustomFunction: Node that executes a custom function.
        Code: Node that executes arbitrary code.
        Agent: Node that invokes an AI agent.
        Orchestration: Node that references another orchestration.
        Classifier: Node that classifies inputs using LLM.
        Wait: Node that pauses execution until a condition is met.
        Action: Node that triggers an action (api).
        Guardrail: Node that enforces guardrails on inputs using LLM.
        Summarizer: Node that summarizes or extracts information from inputs using LLM.
        DecisionCheck: Node that answers one yes/no question with the workflow's model and routes yes, no or unsure.
    """

    CustomFunction = "custom_function"
    Code = "code"
    Agent = "agent"
    Orchestration = "orchestration"
    Classifier = "classifier"
    Wait = "wait"
    Action = "action"
    Guardrail = "guardrail"
    Summarizer = "summarizer"
    SendToEnd = "send_to_end"
    NodePointer = "node_pointer"
    Parallel = "parallel"
    SelfSchedule = "self_schedule"
    GoBack = "go_back"
    DecisionCheck = "decision_check"


class OrchestrationPointerNodeInstructionsMode(str, Enum):
    """Modes for instruction usage in pointer node.

    Attributes:
        Replace: Replaces the traget asset instructions.
        Append: Appends to the traget asset instructions.
    """

    Replace = "replace"
    Append = "append"


class OrchestrationConditionType(str, Enum):
    """Types of conditions for orchestration control flow.

    Attributes:
        Regex: Condition based on regular expression matching.
        Contains: Condition based on substring containment.
        Else: Fallback condition that always matches (executed when no other conditions match).
        Equal: Condition based on equality comparison (path == value).
        NotEqual: Condition based on inequality comparison (path != value).
        GreaterThan: Condition based on greater than comparison (path > value).
        LessThan: Condition based on less than comparison (path < value).
        GreaterThanOrEqual: Condition based on greater than or equal comparison (path >= value).
        LessThanOrEqual: Condition based on less than or equal comparison (path <= value).
        NotEmpty: Condition that checks if a path value is not empty/null.
    """

    Regex = "regex"
    Contains = "contains"
    Else = "else"
    # Classic comparison operators
    Equal = "equal"
    NotEqual = "not_equal"
    GreaterThan = "gt"
    LessThan = "lt"
    GreaterThanOrEqual = "gte"
    LessThanOrEqual = "lte"
    NotEmpty = "not_empty"


class OrchestrationWaitNodeType(str, Enum):
    """Types of wait nodes in orchestration workflows.

    Attributes:
        Webhook: Wait for an external webhook call.
        HITL: Wait for human-in-the-loop interaction.
    """

    Webhook = "webhook"
    HITL = "hitl"


class ApprovalDecision(str, Enum):
    """What a person decided on an approval step. Downstream nodes route on it with ``condition.group_id``.

    Attributes:
        Approve: Continue.
        ApproveWithNotes: Continue, carrying the approver's notes forward as input.
        RequestChanges: Go back with the approver's comments (route it to a GoBack node).
        Reject: Stop the run unless a node routes on it.
    """

    Approve = "approve"
    ApproveWithNotes = "approve_with_notes"
    RequestChanges = "request_changes"
    Reject = "reject"



class ApprovalDecisionOption(XPanderSharedModel):
    """One decision a signed approval offers: its value (what downstream nodes route on), its label and an optional hint."""

    decision: ApprovalDecision
    label: str = Field(..., min_length=1, max_length=40)
    hint: Optional[str] = Field(default=None, max_length=120)


DEFAULT_APPROVAL_DECISIONS = (
    ("approve", "Approve", "It is ready as it is."),
    ("approve_with_notes", "Approve with notes", "Go ahead; the notes travel with it."),
    ("request_changes", "Request changes", "Send it back with the comments."),
    ("reject", "Reject", "Stop here."),
)


def default_approval_decisions() -> List[ApprovalDecisionOption]:
    """All four decisions with their standard labels, the offer of a signed approval that names none."""
    return [ApprovalDecisionOption(decision=ApprovalDecision(d), label=label, hint=hint) for d, label, hint in DEFAULT_APPROVAL_DECISIONS]


APPROVER_CHANNELS = ("email", "slack", "ms-teams", "whatsapp", "telegram")


def known_approver_channels(value: Any) -> Optional[List[str]]:
    """A stored approver channel list, cleaned: never refused, a channel a newer release adds reads as absent, a repeat keeps its first."""
    if not isinstance(value, list):
        return None
    kept: List[str] = []
    for channel in value:
        name = str(channel or "").strip().lower()
        if name in APPROVER_CHANNELS and name not in kept:
            kept.append(name)
    return kept or None


def notified_approver_channels(channels: Optional[List[str]]) -> List[str]:
    """The channels a signed step's approvers hear on: the ones set, else email alone."""
    return list(channels) if channels else ["email"]


def offered_decisions(options: Optional[List[ApprovalDecisionOption]]) -> List[ApprovalDecisionOption]:
    """The decisions an approval offers, in display order: the ones given, else all four."""
    return list(options) if options else default_approval_decisions()

class OrchestrationCondition(XPanderSharedModel):
    """Condition for controlling orchestration flow.

    Attributes:
        type: Type of condition (regex, contains, else, or comparison operators).
        term: The pattern or string to match against. Used for 'regex' and 'contains' types.
        group_id: Optional group ID for group-based classifier routing.
                 When set, routing matches by group ID instead of term matching.
        path: Path to extract value from input data (e.g., "input.client_id" or "client_id").
              Used for comparison operators (equal, not_equal, gt, lt, gte, lte, not_empty).
        value: Value to compare against. Used with comparison operators.
               Not required for 'not_empty' type.
    """

    type: OrchestrationConditionType
    term: Optional[str] = None
    group_id: Optional[str] = None
    path: Optional[str] = None
    value: Optional[Any] = None


class DuplicationPreventionSettings(XPanderSharedModel):
    """Settings for preventing duplicate event processing in workflows.

    When enabled, this prevents the same event from triggering a workflow multiple times
    within a configured time window. Useful for webhooks from services like Stigg or Cal.com
    that may fire the same event multiple times.

    Attributes:
        enabled: Whether duplication prevention is active.
        ttl_minutes: Time window to consider events as duplicates (default: 10 minutes).
        selectors: List of dot-notation paths to extract unique ID components from input.
                   Multiple selectors are combined to form a composite key.
                   Examples:
                   - ["messageId"] - single field
                   - ["input.event_id", "input.user_id"] - composite key
                   - ["triggerEvent", "payload.uid"] - Cal.com style
    """

    enabled: Optional[bool] = False
    ttl_minutes: Optional[int] = 10
    selectors: List[str]  # Required - paths to extract unique identifier components


class OrchestrationRetryStrategy(XPanderSharedModel):
    """Strategy for retrying failed orchestration nodes.

    Attributes:
        enabled: Whether retry is enabled for this node.
        max_retries: Maximum number of retry attempts. Defaults to 3.
    """

    enabled: Optional[bool] = False
    max_retries: Optional[int] = 3


class OrchestrationIterativeStrategy(XPanderSharedModel):
    """Strategy for iteratively executing orchestration nodes.

    Attributes:
        enabled: Whether iterative execution is enabled.
        max_iterations: Maximum number of iterations. Defaults to 3.
        end_condition: Optional condition to stop iteration early.
    """

    enabled: Optional[bool] = False
    max_iterations: Optional[int] = 3
    end_condition: Optional[OrchestrationCondition] = None


class OrchestrationStopStrategy(XPanderSharedModel):
    """Strategy for stopping orchestration execution.

    Attributes:
        enabled: Whether the stop strategy is enabled.
        stop_on_failure: Whether to stop the entire orchestration on node failure.
        stop_on_condition: Optional condition that will stop execution if met.
    """

    enabled: Optional[bool] = False
    stop_on_failure: Optional[bool] = True
    stop_on_condition: Optional[OrchestrationCondition] = None


class OrchestrationClassifierNodeLLMSettings(XPanderSharedModel):
    """LLM configuration for classifier nodes.

    A classifier node that omits these settings runs on the platform default model,
    Claude Opus 5.6 through the Amazon Bedrock global inference profile; the same pair
    xpander_dev_utils uses for new agents and workflows. Pass model_provider and
    model_name explicitly to run a classifier on another model.

    Attributes:
        model_provider: The LLM provider to use. Defaults to AmazonBedrock.
        model_name: Specific model identifier. Defaults to "global.anthropic.claude-opus-5-5".
        llm_credentials_key: Key identifier for stored credentials.
        llm_credentials_key_type: Type of credential key storage. Defaults to XPander.
        llm_credentials: Direct credential object if not using stored credentials.
        llm_api_base: Alternative API Base for the LLM.
        llm_extra_headers: Extra headers to be set to LLM Requests.
    """

    model_provider: Optional[LLMModelProvider] = LLMModelProvider.AmazonBedrock
    model_name: Optional[str] = "global.anthropic.claude-opus-5-5"
    llm_credentials_key: Optional[str] = None
    llm_credentials_key_type: Optional[LLMCredentialsKeyType] = (
        LLMCredentialsKeyType.XPander
    )
    llm_credentials: Optional[LLMCredentials] = None
    llm_api_base: Optional[str] = None
    llm_extra_headers: Optional[Dict[str, str]] = {}


class SchemaOverride(XPanderSharedModel):
    """Schema override for workflow action nodes.

    Allows setting permanent (fixed) values for tool input properties.
    Fields with permanentValue will be removed from the schema sent to the LLM
    and the permanent values will be applied to the payload before execution.

    Attributes:
        input: Input schema with permanentValue fields to override LLM-generated values.
    """

    input: Optional[Dict] = None


class OrchestrationPointerNode(XPanderSharedModel):
    """Node that references an external asset (agent, function, or orchestration).

    Attributes:
        asset_id: Unique identifier of the asset to execute.
        type: Type of asset being referenced.
        output_type: Expected output format. Defaults to Text.
        output_schema: JSON schema for structured output validation.
        instructions: Optional instructions for the pointer node (Action only).
        instructions_mode: Mode to use for pointer node, specifically for agent nodes.
        ignore_response: Should ignore the node result and proceed with previous result?.
        persist_thread_id: Agent nodes: keep one conversation per agent for the whole run, shared by that
            agent's nodes and Go back rounds; each new run starts a new one. False gives the node its own
            conversation in the run. default (True).
        thread_key: Agent nodes only: a key built from workflow variables, with `||` between alternatives
            (the first that fully resolves is used). Each key keeps its own conversation across runs,
            e.g. "pr:{workflow.input.repository.full_name}#{workflow.input.pull_request.number}" gives
            one conversation per pull request; set one when runs must share a conversation. When no
            alternative resolves, persist_thread_id applies.
        schema_override: Optional schema override with permanentValue fields for fixed values.
    """

    asset_id: str
    type: Literal[
        OrchestrationNodeType.Agent,
        OrchestrationNodeType.CustomFunction,
        OrchestrationNodeType.Orchestration,
        OrchestrationNodeType.Action,
    ]

    output_type: Optional[OutputFormat] = OutputFormat.Text
    output_schema: Optional[Dict] = None
    instructions: Optional[str] = None
    instructions_mode: Optional[OrchestrationPointerNodeInstructionsMode] = (
        OrchestrationPointerNodeInstructionsMode.Append
    )
    ignore_response: Optional[bool] = False
    persist_thread_id: Optional[bool] = True
    thread_key: Optional[str] = None
    schema_override: Optional[SchemaOverride] = None


class ClassificationGroup(XPanderSharedModel):
    """A classification group with evaluation criteria and data extraction settings.

    Attributes:
        id: Unique identifier for the group (UUID).
        name: Human-readable name for the group.
        evaluation_criteria: Instructions for when this group should match.
        auto_extract_relevant_data: Whether to automatically extract relevant data for this group.
        data_extraction_keys: Specific JSON paths/keys to extract from input (alternative to auto_extract).
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    evaluation_criteria: str
    auto_extract_relevant_data: Optional[bool] = False
    data_extraction_keys: Optional[List[str]] = None


class OrchestrationClassifierNode(XPanderSharedModel):
    """Node that uses LLM to classify inputs into groups.

    Attributes:
        groups: List of classification groups to evaluate against.
        output_type: Expected output format. Defaults to Text.
        output_schema: JSON schema for structured output validation.
        instructions: Classification or transformation instructions for the LLM.
        examples: Example inputs/outputs to guide the LLM behavior.
        settings: LLM configuration settings.
    """

    groups: List[ClassificationGroup]
    output_type: Optional[OutputFormat] = OutputFormat.Text
    output_schema: Optional[Dict] = None
    instructions: Optional[str] = None
    examples: Optional[List[str]] = []
    settings: OrchestrationClassifierNodeLLMSettings


class OrchestrationGuardrailNode(XPanderSharedModel):
    """Node that uses LLM to evaluate input and enforce guardrails.

    This node uses group-based classification similar to the Classifier node.
    It requires exactly 2 groups with IDs "pass" and "fail":
    - "pass" group: Criteria for when input should pass the guardrail
    - "fail" group: Criteria for when input should fail the guardrail

    Routing behavior:
    - If "pass" matches: Routes to downstream nodes connected via "pass" condition
    - If "fail" matches: Routes to downstream nodes connected via "fail" condition,
      or falls back to end nodes (end-summarizer/end-classifier) if no fail route exists

    Attributes:
        groups: List of 2 ClassificationGroup objects with IDs "pass" and "fail".
        examples: Example inputs/outputs to guide the LLM behavior.
        settings: LLM configuration settings.
    """

    groups: List[ClassificationGroup]
    examples: Optional[List[str]] = []
    settings: OrchestrationClassifierNodeLLMSettings


DECISION_CHECK_YES_AT = 0.8
DECISION_CHECK_NO_AT = 0.3
DECISION_CHECK_ROUTES = ("yes", "no", "unsure")


class OrchestrationDecisionCheckNode(XPanderSharedModel):
    """Node that asks the workflow's own model one yes/no question about its input and routes on the answer.

    The model returns its confidence that the answer is yes, from 0 to 1. At or above yes_at the step
    routes "yes", at or below no_at it routes "no", and anything between routes "unsure". A step under
    a route carries condition.group_id "yes", "no" or "unsure". The yes and no routes are required;
    with no unsure route, an unsure answer stops the run instead of picking a side. The step has no
    model settings of its own: it always runs on the workflow's model.

    Attributes:
        question: One yes/no question about the step's input.
        yes_at: Confidence at or above which the answer is yes. Defaults to 0.8.
        no_at: Confidence at or below which the answer is no. Defaults to 0.3. Must be lower than yes_at.

    The bars are not checked here, so a saved step never loses its question to another definition type;
    the platform refuses bars outside 0 to 1 or crossed when the workflow is saved, and the worker at run start.
    """

    question: str
    yes_at: Optional[float] = DECISION_CHECK_YES_AT
    no_at: Optional[float] = DECISION_CHECK_NO_AT


class OrchestrationDecisionCheckOutput(XPanderSharedModel):
    """What a Decision check step outputs; later conditions read these fields by path.

    Attributes:
        answer: "yes", "no", or "unsure" when the confidence falls between no_at and yes_at.
        confidence: The model's confidence that the answer is yes, from 0 to 1.
        reason: One line from the model on why.
    """

    answer: Literal["yes", "no", "unsure"]
    confidence: float = Field(ge=0, le=1)
    reason: str = ""


class OrchestrationSummarizerNode(XPanderSharedModel):
    """Node that processes large payloads and answers specific questions.

    This node uses an LLM to summarize or extract information from large inputs.

    Attributes:
        instructions: Summarization or question-answering instructions for the LLM.
        examples: Example inputs/outputs to guide the LLM behavior.
        settings: LLM configuration settings.
    """

    instructions: str
    examples: Optional[List[str]] = []
    settings: OrchestrationClassifierNodeLLMSettings


class OrchestrationCodeNode(XPanderSharedModel):
    """Node that executes arbitrary code.

    Attributes:
        code: The code string to execute.
    """

    code: str


class OrchestrationSendToEndNode(XPanderSharedModel):
    """Node that routes execution to end nodes or finishes the workflow.

    When triggered, this node will:
    1. Route to end nodes (end-summarizer, end-classifier) if they exist
    2. Finish workflow execution immediately if no end nodes exist

    Attributes:
        message: Optional message or reason for finishing the workflow.
    """

    message: Optional[str] = None


class OrchestrationNodePointerDefinition(XPanderSharedModel):
    """Definition for a NodePointer node that acts as a graph-position jump.

    A NodePointer jumps execution to another node's position in the graph.
    At resolution time, the pointer adopts the source node's definition, type,
    AND next_node_ids — so after executing the source's logic, the flow
    continues to the source's original downstream targets.
    The pointer keeps its own id, name, condition, and strategies.

    Attributes:
        source_node_id: ID of the node to jump to.
    """

    source_node_id: str


class OrchestrationWaitNode(XPanderSharedModel):
    """Node that pauses execution until an external event occurs.

    Attributes:
        type: Type of wait event (webhook or human-in-the-loop).
        definition: Notification configuration for triggering continuation.
        signed: HITL only. The decision is a signed approval: a review page, a fresh sign-in by a named
            approver, a kept signature record, and four decisions (``ApprovalDecision``) to route on.
        approvers: Emails that may sign. Combined with ``approvers_path``.
        approvers_path: Dot path into the run's input whose value (an email or a list of emails) picks
            approvers at run time, for example the approvers set on a roadmap card. With an ``approver_pool`` only
            emails in it count. Unset or naming no one, the run's own approvers (``run_approvers`` from the trigger,
            else the workflow's run tracking ``approvers_path``, else a Notion page's Approvers property) are taken
            instead, the same way. A path starting with ``step.`` (``step.approvers``) reads the previous step's
            answer instead: the emails there, kept to the pool (else to ``approvers``), replace ``approvers``; naming
            no one, ``approvers`` sign, else the whole pool. With neither a pool nor ``approvers`` no one signs.
        approver_pool: Optional. Who the run input or the run's approvers may pick from. Empty or unset, a step with an
            ``approvers_path`` or no ``approvers`` takes every approver the run brings (whoever starts the run picks
            them), and a step with only ``approvers`` keeps just those. Only org members can ever sign.
        decisions: Which decisions the approvers may sign and their labels, in display order; unset means all four with
            their standard labels. A decision left out is not offered; routing still uses the four values.
        approver_channels: Signed approvals only. Where each approver hears that the review waits: any of ``email``,
            ``slack``, ``ms-teams``, ``whatsapp`` and ``telegram``. Unset means email alone. A chat channel reaches only an
            approver linked on it; an approver no selected channel reaches is emailed. The code to sign always goes by email.
        sign_with_code: Signed approvals only. Whether signing also takes a one-time code emailed to the approver (the
            default). Off, the approver's own signed-in session alone signs (no key or agent token), for steps that
            answer an agent's question rather than approve; the signature records ``auth_method`` ``session``.
        webhook_key: Webhook only. The key that routes a later webhook event of this workflow to this run, for example
            ``github-pr:{workflow.input.repository.full_name}#{workflow.input.pull_request.number}``. ``||`` separates
            alternatives; the first one whose variables all resolve is used. The run waits here until such an event comes.
        webhook_match: Webhook only. Which events resume the run (any one condition matching); unset takes every event
            with the key. An event that does not match starts a new run, as an event with no waiting run does.
        webhook_ttl_seconds: Webhook only. How long the run keeps its key while it waits (60 s to 365 days, default 7 days).
    """

    type: Literal[OrchestrationWaitNodeType.Webhook, OrchestrationWaitNodeType.HITL]
    definition: NotificationDetails
    signed: Optional[bool] = False
    approvers: Optional[List[str]] = None
    approvers_path: Optional[str] = None
    approver_pool: Optional[List[str]] = None
    decisions: Optional[List[ApprovalDecisionOption]] = None
    approver_channels: Optional[List[str]] = None
    sign_with_code: Optional[bool] = True
    webhook_key: Optional[str] = None
    webhook_match: Optional[List[OrchestrationCondition]] = None
    webhook_ttl_seconds: Optional[int] = None

    @field_validator("decisions")
    @classmethod
    def _one_of_each_decision(cls, value: Optional[List[ApprovalDecisionOption]]) -> Optional[List[ApprovalDecisionOption]]:
        # never refused: a workflow that fails to load stops every run; an empty list offers all four, a repeat keeps its first
        if not value:
            return None
        seen: Set[ApprovalDecision] = set()
        kept = [o for o in value if not (o.decision in seen or seen.add(o.decision))]
        return kept

    @field_validator("approver_channels", mode="before")
    @classmethod
    def _known_approver_channels(cls, value: Any) -> Optional[List[str]]:
        return known_approver_channels(value)


class OrchestrationSelfScheduleNode(XPanderSharedModel):
    """Node that pauses the workflow and schedules itself to resume at a later time.

    Worker behavior:
      1. LLM-parse ``when`` (free-text) → absolute ISO-8601 ``run_at``.
      2. Create a row in ``ai_agents_self_schedules`` bound to the current task
         with ``workflow_next_node = target_node_id``.
      3. Pause the task.
      4. When APScheduler fires, the task is re-invoked with
         ``payload_extension["workflow_next_node"] = target_node_id`` and the
         worker resumes at that node, re-running target + its forward cone.

    ``target_node_id`` may point to ANY node (forward, backward, or sibling).
    Loops are bounded by ``max_reschedules``.
    """

    when: str
    target_node_id: str
    prompt: Optional[str] = None
    max_reschedules: int = Field(default=1, ge=1, le=100)


class OrchestrationGoBackNode(XPanderSharedModel):
    """Node that sends the run back to an earlier node and continues from there at once.

    When it runs, the worker rewinds the run to ``target_node_id``: the target and every node after it run
    again, and this node's input (a failed review, test failures, an approver's comments) becomes the
    target's input as feedback. Each fire is one round; once ``max_rounds`` is reached the node passes its
    input on through ``next_node_ids`` instead (for example to a person).

    The graph stays acyclic: the jump is not an edge in ``next_node_ids``.

    Attributes:
        target_node_id: The node to go back to. Must exist in the orchestration.
        max_rounds: How many times this node may send the run back in one run. Defaults to 3.
        feedback_instructions: Optional text put before the feedback when it is handed to the target.
    """

    target_node_id: str
    max_rounds: int = 3
    feedback_instructions: Optional[str] = None

    @field_validator("max_rounds", mode="before")
    @classmethod
    def _rounds_in_range(cls, value):
        """1 to 20; out of range is held to the nearest bound, never a parse failure that would turn the node into another type."""
        try:
            rounds = int(value)
        except (TypeError, ValueError, OverflowError):
            # an infinite count is held to its bound; anything unreadable (NaN, text) takes the default
            if isinstance(value, float) and value == value:
                return 20 if value > 0 else 1
            return 3
        return min(max(rounds, 1), 20)


class RunTrackingSubject(XPanderSharedModel):
    """Where a tracked workflow reads its subject (what a run is about) from the run's input.

    Attributes:
        type_key: The organization's subject type, for example ``feature``.
        key_path: Dot path to the subject's key, for example ``card.id``.
        name_path: Dot path to the subject's display name.
        url_path: Dot path to a link to the subject.
    """

    type_key: str
    key_path: str
    name_path: Optional[str] = None
    url_path: Optional[str] = None


class WorkflowRunTracking(XPanderSharedModel):
    """Run records for a workflow: one record per run, kept up to date by the engine.

    Attributes:
        enabled: Whether runs of this workflow get a run record.
        subject: Where the subject comes from. Without it a run has no subject until a step sets one.
        process_id: The process this workflow is a stage of.
        stage: The stage's position in that process, from 1.
        approvers_path: Path into the run's input whose emails are the run's approvers when the trigger names none
            (list indexes and ``{a}-{b}`` templates as in the subject paths); a signed step with an ``approver_pool``
            keeps only those in it, and a step's own ``approvers_path`` wins for that step.
    """

    enabled: Optional[bool] = False
    subject: Optional[RunTrackingSubject] = None
    process_id: Optional[str] = None
    stage: Optional[int] = Field(default=None, ge=1)
    approvers_path: Optional[str] = Field(default=None, max_length=500)


class WorkflowRunsAsMode(str, Enum):
    """Whose identity a workflow's agent steps run as."""

    Agents = "agents"
    Starter = "starter"
    User = "user"


class WorkflowRunsAs(XPanderSharedModel):
    """Whose identity the agent steps of every run use.

    Attributes:
        mode: "agents" runs each agent step as that agent's background user (its default user and per-connector
            overrides); "starter" runs every step as the person who started the run; "user" runs every step as user_id.
            A workflow that never set it runs as "starter"; a new workflow is created with "agents".
        user_id: The org member every step runs as; only with mode "user".
        user_email: The named member's email, written by the server when the workflow is saved; only with mode "user".
        user_first_name: The named member's first name, written with user_email.
        user_last_name: The named member's last name, written with user_email.
    """

    mode: WorkflowRunsAsMode = WorkflowRunsAsMode.Starter
    user_id: Optional[str] = Field(default=None, max_length=100)
    user_email: Optional[str] = Field(default=None, max_length=320)
    user_first_name: Optional[str] = Field(default=None, max_length=200)
    user_last_name: Optional[str] = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _user_only_for_a_named_person(self) -> "WorkflowRunsAs":
        if self.mode != WorkflowRunsAsMode.User:
            self.user_id = self.user_email = self.user_first_name = self.user_last_name = None
            return self
        try:
            self.user_id = str(UUID(str(self.user_id or "")))
        except ValueError:
            raise ValueError("runs_as.user_id must be the id of an organization member when runs_as.mode is 'user'")
        return self


# far past any canvas a person can see at the editor's smallest zoom
UI_OFFSET_LIMIT = 100_000


class OrchestrationNodeUiOffset(XPanderSharedModel):
    """Where a person moved a step on the workflow canvas, in canvas pixels from the place the automatic layout gives it."""

    x: float = Field(ge=-UI_OFFSET_LIMIT, le=UI_OFFSET_LIMIT)
    y: float = Field(ge=-UI_OFFSET_LIMIT, le=UI_OFFSET_LIMIT)


class OrchestrationNode(XPanderSharedModel):
    """A node in an orchestration workflow.

    Represents a single execution unit in an orchestration with control flow,
    execution strategies, and a specific node type definition.

    Attributes:
        type: Type of the node (must match the definition type).
        id: Unique identifier for the node. Auto-generated if not provided.
        next_node_ids: List of IDs of the next nodes to execute.
        name: Human-readable name for the node.
        description: Detailed description of the node's purpose.
        condition: Conditional logic for executing this node.
        retry_strategy: Strategy for retrying failed executions.
        iterative_strategy: Strategy for iterative execution.
        stop_strategy: Strategy for stopping the workflow.
        definition: The actual node implementation (code, classifier, pointer, or wait).
        input_type: Expected input format. Defaults to Text.
        input_schema: JSON schema for structured input validation.
        input_instructions: Instructions to use for structured input.
        agentic_context_input_instructions: Instructions to use for agentic context injection.
        agentic_context_output_instructions: Instructions to use for agentic context update.
        ui_offset: Where a person moved the step on the canvas laid out left to right. Only the web app's layout reads it; no run does.
        ui_offset_tb: The same for the canvas laid out top to bottom, kept apart so a move in one layout never shifts the other.
    """

    type: OrchestrationNodeType
    id: str = Field(default_factory=lambda: str(uuid4()))
    next_node_ids: List[str] = Field(default_factory=list)
    name: Optional[str] = None
    description: Optional[str] = None
    condition: Optional[OrchestrationCondition] = None
    retry_strategy: Optional[OrchestrationRetryStrategy] = Field(
        default_factory=OrchestrationRetryStrategy
    )
    iterative_strategy: Optional[OrchestrationIterativeStrategy] = Field(
        default_factory=OrchestrationIterativeStrategy
    )
    stop_strategy: Optional[OrchestrationStopStrategy] = Field(
        default_factory=OrchestrationStopStrategy
    )
    definition: Union[
        OrchestrationCodeNode,
        OrchestrationClassifierNode,
        OrchestrationPointerNode,
        OrchestrationWaitNode,
        OrchestrationGuardrailNode,
        OrchestrationDecisionCheckNode,
        OrchestrationSummarizerNode,
        OrchestrationSendToEndNode,
        OrchestrationSelfScheduleNode,
        OrchestrationGoBackNode,
        OrchestrationNodePointerDefinition,
        "OrchestrationParallelNode",
    ]
    input_type: Optional[OutputFormat] = OutputFormat.Text
    input_schema: Optional[Dict] = None
    input_instructions: Optional[str] = None
    agentic_context_input_instructions: Optional[str] = None
    agentic_context_output_instructions: Optional[str] = None
    return_this: Optional[bool] = False
    ui_offset: Optional[OrchestrationNodeUiOffset] = None
    ui_offset_tb: Optional[OrchestrationNodeUiOffset] = None

    @field_validator("ui_offset", "ui_offset_tb", mode="wrap")
    @classmethod
    def _unreadable_offset_is_no_offset(cls, value, handler):
        """A place on the canvas never fails a save: one that is not two numbers in range puts the step back in its automatic place."""
        try:
            return handler(value)
        except ValidationError:
            return None


class OrchestrationParallelNode(XPanderSharedModel):
    """Node that executes multiple child nodes in parallel.

    All child nodes receive the same input (the output of the preceding node).
    When all child nodes complete, their results are combined:
    - JSON outputs are merged into a single JSON object keyed by node name.
    - String outputs are concatenated with node name headers.

    Attributes:
        nodes: List of child OrchestrationNode objects to execute in parallel.
        output_type: Expected output format for the combined result. Defaults to Text.
        output_schema: JSON schema for structured output validation of the combined result.
        output_instructions: Instructions for transforming the combined output into the schema.
    """

    nodes: List[OrchestrationNode]
    output_type: Optional[OutputFormat] = OutputFormat.Text
    output_schema: Optional[Dict] = None
    output_instructions: Optional[str] = None


# Rebuild OrchestrationNode to resolve the forward reference to OrchestrationParallelNode
OrchestrationNode.model_rebuild()


# ===== DAG VALIDATION UTILITIES =====


def _is_reachable(
    start_id: str,
    target_id: str,
    node_map: Dict[str, "OrchestrationNode"],
    visited: Optional[Set[str]] = None,
) -> bool:
    """Check if target_id is reachable from start_id by following next_node_ids."""
    if visited is None:
        visited = set()
    if start_id == target_id:
        return True
    if start_id in visited:
        return False
    visited.add(start_id)
    node = node_map.get(start_id)
    if not node:
        return False
    for next_id in node.next_node_ids or []:
        if _is_reachable(next_id, target_id, node_map, visited):
            return True
    return False


def validate_go_back_targets(
    nodes: List["OrchestrationNode"],
) -> List[Tuple[str, str]]:
    """Validate that every go-back node points at an earlier node: one it is reachable from through next_node_ids.

    Args:
        nodes: List of orchestration nodes forming the graph.

    Returns:
        List of ``(go_back_node_id, invalid_target_id)`` tuples. Empty means every target resolves.
    """
    known_ids = {n.id for n in nodes}
    children = {n.id: list(n.next_node_ids or []) for n in nodes}

    def reaches(start: str, goal: str) -> bool:
        seen, stack = set(), list(children.get(start, []))
        while stack:
            current = stack.pop()
            if current == goal:
                return True
            if current not in seen:
                seen.add(current)
                stack.extend(children.get(current, []))
        return False

    invalid: List[Tuple[str, str]] = []
    for n in nodes:
        if n.type != OrchestrationNodeType.GoBack:
            continue
        target = getattr(n.definition, "target_node_id", None)
        if not target or target not in known_ids or target == n.id or not reaches(target, n.id):
            invalid.append((n.id, target or ""))

    def nested(children) -> None:
        # a go back inside a parallel block would rewind mid-block: only top-level steps may go back
        for child in children or []:
            if child.type == OrchestrationNodeType.GoBack:
                invalid.append((child.id, getattr(child.definition, "target_node_id", None) or ""))
            nested(getattr(child.definition, "nodes", None))

    for n in nodes:
        nested(getattr(n.definition, "nodes", None))
    return invalid


def validate_dag(nodes: List["OrchestrationNode"]) -> List[Tuple[str, str]]:
    """Validate that the orchestration graph is a valid DAG (no cycles).

    Uses DFS-based cycle detection with three-color marking.

    Args:
        nodes: List of orchestration nodes forming the graph

    Returns:
        List of (from_id, to_id) tuples representing back-edges that form cycles.
        Empty list means the graph is a valid DAG.
    """
    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {node.id: WHITE for node in nodes}
    node_map = {node.id: node for node in nodes}
    back_edges: List[Tuple[str, str]] = []

    def dfs(node_id: str) -> None:
        color[node_id] = GRAY
        node = node_map.get(node_id)
        if node:
            for next_id in node.next_node_ids or []:
                if next_id not in color:
                    continue
                if color[next_id] == GRAY:
                    back_edges.append((node_id, next_id))
                elif color[next_id] == WHITE:
                    dfs(next_id)
        color[node_id] = BLACK

    for node in nodes:
        if color[node.id] == WHITE:
            dfs(node.id)

    return back_edges


def can_add_edge(
    nodes: List["OrchestrationNode"],
    from_id: str,
    to_id: str,
) -> bool:
    """Check whether adding an edge from_id -> to_id keeps the graph acyclic.

    An edge creates a cycle iff from_id is already reachable from to_id.

    Args:
        nodes: Current list of orchestration nodes
        from_id: Source node ID for the proposed edge
        to_id: Target node ID for the proposed edge

    Returns:
        True if the edge is safe (forward jump), False if it would create a cycle.
    """
    node_map = {node.id: node for node in nodes}
    if from_id not in node_map or to_id not in node_map:
        return False
    return not _is_reachable(to_id, from_id, node_map)
