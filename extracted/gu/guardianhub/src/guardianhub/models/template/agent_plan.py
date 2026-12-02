"""Agent planning and execution models for the GuardianHub system.

This module contains Pydantic models for agent planning, mission execution,
and inter-agent communication within the GuardianHub ecosystem.
"""
import time
from typing import List, Dict, Any, Optional, Literal, Union
from uuid import uuid4
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
from ..registry.registry import register_model
from ...config.settings import settings


# =============================================================================
# Core Planning Models & Structural Extensions
# =============================================================================

class DNAExpectationContract(BaseModel):
    """🎯 THE DYNAMIC SCHEMA CONTRACT:
    Completely decoupled from internal enums. Accepts user-defined schemas
    from the UI to shape arbitrary multi-perspective extraction runs dynamically.
    """
    model_config = ConfigDict(extra='allow')

    # 🚀 BACKWARDS COMPATIBILITY FIX: Defaulted to make this field fully optional
    purpose_label: str = Field(
        default="GENERIC_AUDIT",
        description="A human-readable designation of the intent context frame (e.g., 'SaaS Sales Pitch', 'DPDP Audit','Tax Analysis')."
    )

    # 🚀 THE DECOUPLER: Defaulted to empty dict factory to prevent schema breakage
    expectation_schema: Dict[str, Any] = Field(
        default_factory=dict,
        description="Standard JSON Schema defining the target attributes, formats, and entities to extract and analyze."
    )

    target_downstream_executor: str = Field(
        default="SUTRAM_MESH_ROUTER",
        description="The designated engine destination identifier (e.g., 'SUTRAM_SALES_IGNITION')."
    )


class SchemaKeyValuePair(BaseModel):
    """Gemini-safe way to handle dynamic arguments."""
    model_config = ConfigDict(extra='forbid')
    key: str
    value: str


@register_model
class SovereignStep(BaseModel):
    """
    THE ONE MODEL:
    The universal contract for Intent (Architect), Storage (DB), and Action (Muscle).
    """
    model_config = ConfigDict(
        populate_by_name=True,
        extra='ignore',
        arbitrary_types_allowed=True
    )

    # 1. Identity
    step_id: str = Field(default_factory=lambda: f"step_{uuid4().hex[:4]}")
    step_name: str = Field(..., description="Human name of the operation.")

    # 2. Dynamic Routing (Aliases ensure tool_name/action_name symmetry)
    tool_name: str = Field(..., alias="action_name", description="The tool or semantic blueprint ID.")

    # 3. Arguments (The Bridge: List[KV] for LLM -> Dict for Code)
    tool_args: Dict[str, Any] = Field(
        default_factory=dict,
        alias="action_input",
        description="Execution arguments."
    )

    intervention_workflow_name: Optional[str] = Field(
        default=None,
        description="The specific child workflow this step should trigger."
    )

    dependencies: List[str] = Field(default_factory=list)
    status: str = "pending"
    session_id: Optional[str] = None
    agent_name: Optional[str] = None
    is_dry_run: bool = False

    @field_validator('tool_args', mode='before')
    @classmethod
    def dharma_normalization(cls, v: Any) -> Dict[str, Any]:
        """
        🚀 THE DHARMA GATE:
        If LLM sends [{'key': 'k', 'value': 'v'}], we flatten it.
        If it's already a Dict, we let it pass.
        """
        if isinstance(v, list):
            return {
                (item.get('key') if isinstance(item, dict) else item.get('key', '')):
                    (item.get('value') if isinstance(item, dict) else item.get('value', ''))
                for item in v if item
            }
        return v or {}


@register_model
class MacroPlan(BaseModel):
    model_config = ConfigDict(extra='allow')

    confidence_score: float = Field(default=0.0, description="Confidence score")
    reflection: str = Field(default="", description="The Architect's reasoning for this plan")
    metadata: List[SchemaKeyValuePair] = Field(default_factory=list)
    steps: List[SovereignStep] = Field(default_factory=list)
    probe_report: Dict[str, Any] = Field(
        default_factory=dict,
        description="The live file inventory matrix containing exact column anomalies and Clause 11 states"
    )
    enable_gates: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="These will be the gates which will get appended to workflow.gate_statuses"
    )


class MacroPlanResponse(BaseModel):
    """Response model for the LLM's planning output."""
    plan: List[SovereignStep] = Field(default_factory=list, description="List of plan steps")
    reflection: Optional[str] = Field(default="", description="Reasoning behind the plan")

# 🚀 THE PIECE DE RÉSISTANCE: The concrete model required for your structured judge invoke
@register_model
class VulnerabilityAssessmentSchema(BaseModel):
    """Target schema structure for content-driven corporate bottleneck extraction."""
    rating: Literal["HIGH", "MEDIUM", "LOW"] = Field(
        ...,
        description="Operational optimization priority rating based on the severity of vulnerabilities visible or inferred."
    )
    vectors: List[str] = Field(
        ...,
        description="Explicit, context-driven engineering or execution pain points extracted directly from their business reality."
    )

@register_model
def mission_owner(requested_by: Optional[str], metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
    """A mission's owner as stored (lower-case email): explicit requested_by, else the metadata's source_user
    (missions Dhruv starts from mail) or user_id (missions started in Sutram). None when nothing names a person."""
    meta = metadata if isinstance(metadata, dict) else {}
    for value in (requested_by, meta.get("requested_by"), meta.get("source_user"), meta.get("user_id")):
        if isinstance(value, str) and "@" in value and value.strip().lower() not in ("no_user_passed",):
            return value.strip().lower()
    return None


class MissionRequest(BaseModel):
    """
    The Master Execution Intent Block: Explicitly driven from the root
    by polymorphic contract schemas to unlock multi-perspective processing loops.
    """
    model_config = ConfigDict(populate_by_name=True, arbitrary_types_allowed=True)

    session_id: str
    trace_id: Optional[str] = None
    mission_request_id: Optional[str] = None
    lineage_key: Optional[str] = None  # MissionLineage (graph) this run belongs to; DNA = template_id
    # Who the mission is for (email): the person who asked, or the agent account an automated mission runs as.
    # Filled from metadata source_user / user_id when not given; the mission ledger stores it as a column.
    requested_by: Optional[str] = None
    agent_name: str = "specialist"
    intervention_workflow_name: Optional[str] = None

    is_dry_run: bool = False
    template_id: str = "NO_TEMPLATE_ID"
    sub_objective: str = "NO_SUB_OBJECTIVE"
    assigned_mission_intent: str = "NO_MISSION_ASSIGNED"
    active_template_id: str = "NO_TEMPLATE_ID"
    mission_dna: str = "Audit Only"
    callback_url: str = settings.endpoints.SUTRAM_CALLBACK_URL
    sutram_base_url: str = settings.endpoints.SUTRAM_BASE_URL
    history_limit: int = 5
    min_success_score: float = 0.7
    risk_threshold: float = 0.7

    # 🚀 SAFE DEFAULT BASELINE: Will fall back smoothly to generic audits on old records
    global_context_frame: str = Field(
        default="GENERIC_AUDIT",
        description="The operational perspective lens passed down from the UI initialization layer."
    )

    # 🚀 SAFE OPTIONAL BLOCK: Safe to omit, won't interrupt legacy ingress workflows
    dna_expectation_contract: Optional[DNAExpectationContract] = Field(
        default=None,
        description="User-defined structure containing the targeted output schemas required from the data blueprint."
    )

    macro_plan: Optional[MacroPlan] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    debug_mode: bool = True

    @field_validator('macro_plan')
    @classmethod
    def must_have_steps(cls, v: Optional[MacroPlan]) -> Optional[MacroPlan]:
        if v is not None and (not v.steps or len(v.steps) == 0):
            raise ValueError("Mission rejected: Sutram provided an empty MacroPlan.")
        return v

    @model_validator(mode="after")
    def _owner(self) -> "MissionRequest":
        self.requested_by = mission_owner(self.requested_by, self.metadata)
        return self

    @property
    def effective_intervention_workflow(self) -> str:
        """Resolves the workflow name: explicit override > convention."""
        if self.intervention_workflow_name:
            return self.intervention_workflow_name
        return f"{self.agent_name}_InterventionWorkflow"

    @property
    def technical_context(self) -> Dict[str, Any]:
        """Provides a unified bundle for activity arguments, carrying core context variables seamlessly."""
        return {
            "session_id": self.session_id,
            "trace_id": self.trace_id,
            "template_id": self.active_template_id,
            "agent_name": self.agent_name,
            "is_dry_run": self.is_dry_run,
            "workflow_name": self.effective_intervention_workflow,
            "global_context_frame": self.global_context_frame,
            "dna_expectation_contract": self.dna_expectation_contract.model_dump() if self.dna_expectation_contract else None
        }