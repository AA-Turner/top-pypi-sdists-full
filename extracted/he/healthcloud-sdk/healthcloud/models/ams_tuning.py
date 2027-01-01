"""Handwritten models for the AMS agent and VibeCoder response contracts."""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Self

from .base import ApiModel, JsonValue

__all__ = [
    "AgentConfig",
    "TuningAttachment",
    "TuningMessage",
    "TuningPlan",
    "TuningPlanSummary",
    "TuningPlanPage",
    "TuningReviewFinding",
    "TuningSession",
]


@dataclass
class _AmsModel(ApiModel):
    @classmethod
    def from_dict(cls, data: dict[str, JsonValue] | None) -> Self | None:
        """AMS uses snake_case fields; nested JSON and language keys are opaque.

        Avoid ApiModel's recursive vendor-key normalization, which would change
        plan changes and language tags such as ``en-US``.
        """
        if data is None:
            return None
        return cls(**{item.name: data[item.name] for item in fields(cls) if item.name in data})


@dataclass
class AgentConfig(_AmsModel):
    id: str
    tenant_id: str
    name: str
    type: str
    key: str | None = None
    config_version: int | None = None
    instructions: str = ""
    greetings: dict[str, str] = field(default_factory=dict)
    created_by_user_id: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    created_date: str | None = None
    status: str = "active"
    active: bool = True
    is_default: bool = False
    is_orchestrator: bool = False
    model: str | None = None
    mode: str = "single"
    description: str | None = None
    voice: str | None = None
    requires_auth: bool = True
    language: str | None = None
    supported_languages: list[str] = field(default_factory=list)
    allowed_roles: list[str] = field(default_factory=list)
    required_scopes: list[str] = field(default_factory=list)
    patient_context_required: bool = False
    opening_card: dict[str, JsonValue] | None = None
    opening_suggestions: bool = False
    opening_suggestions_options: dict[str, list[dict[str, str]]] | None = None
    suggestion_instructions: str | None = None
    utility_instructions: str | None = None
    utility_action_output_format: str | None = None
    utility_execution_context: str | None = None
    guardrails_input: list[str] = field(default_factory=list)
    guardrails_output: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    data_sources: list[str] = field(default_factory=list)
    department_id: str | None = None
    team_id: str | None = None
    health_service_id: str | None = None
    skill_ids: list[str] = field(default_factory=list)
    tool_ids: list[str] = field(default_factory=list)
    policy_ids: list[str] = field(default_factory=list)
    guardrail_ids: list[str] = field(default_factory=list)
    data_source_ids: list[str] = field(default_factory=list)
    runtime_configuration: dict[str, JsonValue] | None = None
    tts_model: str | None = None
    artifact_kinds: dict[str, JsonValue] = field(default_factory=dict)
    custom_tools: dict[str, JsonValue] = field(default_factory=dict)
    workflow: dict[str, JsonValue] | None = None


@dataclass
class TuningSession(_AmsModel):
    id: str
    tenant_id: str
    user_id: str
    agent_id: str | None = None
    operation: str = "modify"
    mode: str = "plan"
    status: str = "active"
    # Protected free text: never in a repr, a log line or a traceback.
    initial_prompt: str | None = field(default=None, repr=False, metadata={"sensitive": True})
    created_at: str | None = None
    updated_at: str | None = None
    expires_at: str | None = None


@dataclass
class TuningMessage(_AmsModel):
    """One governed authoring message inside a VibeCoder session.

    ``content`` is protected free text: it is never included in a CLI
    projection, error message or log line.
    """

    id: str
    tenant_id: str
    session_id: str
    user_id: str
    role: str
    # Protected free text: never in a repr, a log line or a traceback.
    content: str = field(repr=False, metadata={"sensitive": True})
    mode: str = "plan"
    attachment_ids: list[str] = field(default_factory=list)
    plan_id: str | None = None
    model: str | None = None
    idempotency_key: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


@dataclass
class TuningAttachment(_AmsModel):
    """One file attached to a governed authoring session.

    The server has two shapes behind the same routes and this model accepts
    both: a *draft* attachment (the session has no ``agent_id``) carries
    ``session_id``/``user_id`` and no ``storage_key``, while an *agent-backed*
    attachment carries ``storage_key``, ``content_hash`` and the indexing
    fields instead. ``filename`` is already the server's safe filename.

    ``storage_key`` and ``content_hash`` name the stored object, so no CLI
    projection may include them.
    """

    id: str
    tenant_id: str
    filename: str
    content_type: str | None = None
    size_bytes: int | None = None
    session_id: str | None = None
    user_id: str | None = None
    agent_id: str | None = None
    created_by_user_id: str | None = None
    storage_key: str | None = None
    content_hash: str | None = None
    index_status: str | None = None
    index_error: str | None = None
    indexed_at: str | None = None
    chunk_count: int | None = None
    created_at: str | None = None
    updated_at: str | None = None


@dataclass
class TuningReviewFinding(_AmsModel):
    message: str
    severity: str = "advisory"


@dataclass
class TuningPlan(_AmsModel):
    id: str
    tenant_id: str
    user_id: str
    session_id: str
    plan_hash: str
    model: str
    status: str
    agent_id: str | None = None
    base_config_version: int | None = None
    plan_json: dict[str, JsonValue] = field(default_factory=dict)
    validation_errors: list[str] = field(default_factory=list)
    review_warnings: list[TuningReviewFinding] = field(default_factory=list)
    created_at: str | None = None
    updated_at: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_status: str = "unavailable"
    estimated_cost: float = 0.0
    attachment_snapshot_hash: str | None = None
    # The server reports ``not_applicable`` because its publication outbox is a
    # no-op while the runtime reads agent configuration from Postgres. It is a
    # status code, never a runtime or serving claim.
    publication_status: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, JsonValue] | None) -> Self | None:
        result = super().from_dict(data)
        if result is not None:
            result.review_warnings = [TuningReviewFinding.from_dict(item) for item in data.get("review_warnings", [])]
        return result


@dataclass
class TuningPlanSummary(_AmsModel):
    """Stored-plan discovery metadata, without protected review content."""

    id: str
    tenant_id: str
    session_id: str
    agent_id: str | None
    operation: str
    base_config_version: int | None
    plan_hash: str
    status: str
    created_at: str
    updated_at: str


@dataclass
class TuningPlanPage(_AmsModel):
    tenant_id: str
    session_id: str
    plans: list[TuningPlanSummary]
    next_before_plan_id: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, JsonValue] | None) -> Self | None:
        if not isinstance(data, dict) or not isinstance(data.get("plans"), list):
            raise ValueError("plan discovery must return a page of metadata")
        result = super().from_dict(data)
        result.plans = []
        for item in data["plans"]:
            if not isinstance(item, dict):
                raise ValueError("plan discovery metadata must be an object")
            result.plans.append(TuningPlanSummary.from_dict(item))
        return result
