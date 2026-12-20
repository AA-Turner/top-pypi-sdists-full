# models/agent_models.py
import time
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Any, Literal
from uuid import uuid4
from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, Optional, Union
from uuid import uuid4

from pydantic import BaseModel, Field, field_serializer, field_validator, ConfigDict
from .registry.registry import register_model
from .governance import DNAGovernance


from enum import Enum

class GateType(str, Enum):
    CONSENT = "CONSENT_REQUIRED"
    CLARIFICATION = "CLARIFICATION_REQUIRED"
    PAYMENT = "PAYMENT_REQUIRED"
    COMPLIANCE_SIGN_OFF = "COMPLIANCE_SIGN_OFF"

class GateStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class ApprovalGate(BaseModel):
    gate_type: GateType
    status: GateStatus = GateStatus.PENDING
    description: str
    approved_at: Optional[datetime] = None
    approved_by: Optional[str] = None



@register_model
class MissionBlueprintDNA(BaseModel):
    """
    The 'Pattern DNA' evolved from Agent Specs and Sutram Reflection.
    Defines the Mission Brief, Persona-based limits, and Success metrics.
    """
    # --- TENANT GOVERNANCE ---
    tenant_id: str = Field(..., description="Unique ID for the Organization/Tenant")

    # --- IDENTITY & LINEAGE ---
    title: str = Field(..., description="DNA User Friendly Title")
    lineage_key: str = Field(..., description="DNA-SCRAP-INTELLIGENCE")
    template_id: str = Field(..., description="TPL-<INTENT>-<ROLE>")
    mission_category: str = Field(..., description="e.g., 'Remediation', 'Audit', 'Recon'")
    archetype: str = Field(default="RECON", description="The behavioral pattern (EXTRACT, AUDIT, etc.)")
    # --- MISSION BRIEF (The Blueprint) ---
    brief_summary: str = Field(..., description="The 'Intent' for the Specialist Colonel")
    success_criteria: List[Union[str, Dict[str, Any]]] = Field(
        default_factory=list,
        description="Verifiable outcomes: a sentence (guidance), or {criterion, step, done_when} (a step check that "
                    "decides the verdict) or {criterion, eval, sample, target} (a Langfuse evaluator). "
                    "guardianhub.agents.success_criteria"
    )

    @field_validator("success_criteria")
    @classmethod
    def _criteria_are_well_formed(cls, value: List[Any]) -> List[Any]:
        from guardianhub.agents import success_criteria
        problems = success_criteria.validate(value)
        if problems:
            raise ValueError("; ".join(problems))
        return value
    required_gates: List[GateType] = Field(default_factory=list)

    # NEW: The 'Why'. Critical for Intelligence Briefings
    mission_rationale: Optional[str] = Field(None, description="Strategic justification for this pattern")

    # --- PERSONA & SAFETY (The Governance) ---
    target_persona: str = Field(..., description="Target user role (e.g. SRE, Admin)")
    auth_level_required: int = Field(default=1, description="Minimum auth level to execute")
    safety_constraints: List[str] = Field(
        default_factory=lambda: ["Read-Only by default"],
        description="Guardrails (e.g., 'No service restarts without human approval')"
    )

    # Runtime governance (models/governance.py): the gateway profile that governs this DNA's missions (wins over the
    # purpose / lineage match) and rules that may only tighten it. The policy itself lives on the profile.
    governance: Optional[DNAGovernance] = Field(
        default=None, description="{profile, overrides}: the gateway profile governing these missions, tightened")

    # NEW: Escalation path if the mission fails or safety is breached
    escalation_policy: Optional[str] = Field(default="SRE_LEAD_NOTIFY", description="Who to alert on failure")

    # --- DYNAMIC TOPOLOGY (The Graph Link) ---
    required_context_domains: List[str] = Field(
        default_factory=list,
        description="Which graph domains to query (e.g. ['k8s', 'networking', 'cmdb'])"
    )

    # NEW: Impact Radius metadata for the UI
    estimated_blast_radius: Literal["Entity", "Namespace", "Cluster", "Global"] = Field("Entity")

    # --- DURABILITY & SLA (The Temporal Layer) ---
    # These will be used to configure the Temporal Workflow timeouts automatically
    execution_timeout_seconds: int = Field(default=3600, description="Max time for the Colonel to complete the mission")
    max_retries: int = Field(default=3, description="Standard retry policy for this specific pattern")

    # --- UI & NARRATIVE (The Intelligence Briefing) ---
    # Metadata for the Mission Control frontend
    ui_config: Dict[str, Any] = Field(
        default_factory=lambda: {"icon": "shield-check", "theme": "default"},
        description="Visualization hints for the dashboard"
    )

    # NEW: Narrative blueprint for the final After-Action Report
    briefing_template: str = Field(
        default="Mission {mission_id} handled {intent} for {target_persona}.",
        description="Standardized reporting structure for briefings"
    )



    # --- SYSTEM METADATA ---
    metadata: Dict[str, Any] = Field(default_factory=dict)
    version: str = Field(default="1.0.0")
    created_at: datetime = Field(default_factory=lambda: datetime.now(tz=timezone.utc))
    last_evolved_at: Optional[datetime] = None
    reflection_count: int = Field(default=0)

    # 🟢 THE PURE V2 WAY:
    # Force ISO format during ANY JSON serialization attempt
    @field_serializer('created_at', 'last_evolved_at')
    def serialize_dt(self, dt: datetime, _info):
        return dt.isoformat() if dt else None



    # One model_config: a second one replaced the first, so extra='forbid' never applied and unknown fields were
    # dropped silently. Still 'ignore' (stored DNAs carry extra keys); the fields that matter are typed.
    model_config = ConfigDict(
        populate_by_name=True,
        extra='ignore',
        json_schema_extra={
            "example": {
                "template_id": "TPL-RECON-SRE",
                "created_at": "2026-01-24T07:28:54Z"
            }
        }
    )



@register_model
class SovereignExecutionEnvelope(BaseModel):
    """
    The 'Satellite Envelope' that wraps the Mission DNA for live deployment.
    This is what moves through the MCP and Temporal layers.
    """
    model_config = ConfigDict(protected_namespaces=())

    # 🎯 1. LIVE TELEMETRY
    session_id: str = Field(default_factory=lambda: f"SES-{uuid4().hex[:8]}")
    trace_id: Optional[str] = None
    span_id: Optional[str] = None

    # 🧬 2. THE REUSED TRUTH
    mission_dna: MissionBlueprintDNA

    # ⚙️ 3. TOOL OVERRIDES
    # These are the specific arguments the LLM extracted (e.g. table_name, query)
    tool_parameters: Dict[str, Any] = Field(default_factory=dict)
    tool_name: Optional[str] = None