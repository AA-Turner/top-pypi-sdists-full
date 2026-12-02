from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any, Optional, List, Literal
from guardianhub.models.registry.registry import register_model


@register_model
class EnrichedPayload(BaseModel):
    """
    The 'Refined Intelligence' packet.
    Converts raw LLM intent into a machine-executable payload.
    """
    tool_name: str = Field(..., description="The literal name of the tool to be executed.")
    table: Optional[str] = Field(None, description="The target database table (e.g., 'incident', 'change_request').")
    sysparm_query: Optional[str] = Field(None, description="ServiceNow encoded query string.")
    params: Dict[str, Any] = Field(default_factory=dict, description="Generic parameters for non-SNOW tools.")
    rationale: str = Field(..., description="Brief technical justification for these specific parameters.")

    @field_validator('table')
    @classmethod
    def validate_table_name(cls, v: Optional[str]) -> Optional[str]:
        if v and v.lower() not in ["incident", "change_request", "cmdb_ci", "sys_user"]:
            # Optional: Strict enforcement of allowed tables
            pass
        return v

@register_model
class EnrichedResponse(BaseModel):
    """The structured output wrapper for the Tactical LLM call."""
    payload: EnrichedPayload
    confidence: float = Field(ge=0.0, le=1.0)



@register_model
class DhatuInductionResponse(BaseModel):
    keyword_trigger: str = Field(
        ...,
        description="The core phrase or keyword snippet extracted from the text triggering this Dhatu."
    )
    dhatu_root: str = Field(
        ...,
        description="Proper Sanskrit-derived Pāṇinian Dhatu root in snake_case (e.g., vittīya_lekhā)."
    )
    display_name: str = Field(
        ...,
        description="Human-readable title case display name for UI rendering."
    )
    devanagari: str = Field(
        ...,
        description="Accurate Devanagari script representation of the root."
    )
    gujarati: str = Field(
        ...,
        description="Accurate Gujarati script representation of the root."
    )
    description: str = Field(
        ...,
        description="A concise one-line description of the operational scope."
    )
    action_command: str = Field(
        ...,
        description="Safe, deterministic uppercase execution command starting with EXECUTE_."
    )

@register_model
class CIEnrichmentContract(BaseModel):
    # Commercial & System Info
    product_identifier: str = Field(
        description="Exact brand or vendor product name (e.g., 'MySQL', 'Aura LLM', 'Kafka')")
    hierarchy_path_hint: str = Field(
        description="Logical dotted category path (e.g., infrastructure.database.relational)")
    synonyms: List[str] = Field(description="Common enterprise synonyms, abbreviations, and slang used for this asset")

    # 1. Linguistic Morphology (The Noun)
    pratipadika_key: str = Field(description="ASCII SLP1 noun stem (e.g., 'prajñā', 'tathyajālam')")
    devanagari_label: str = Field(description="Precise Devanagari rendering of the Noun (e.g., 'प्रज्ञा', 'तथ्यजालम्')")
    english_translation: str = Field(description="Literal English translation of the Sanskrit Noun")

    linga: Literal["PUMLLINGA", "STRILINGA", "NAPUMSAKALINGA"] = Field(description="Gender classification")
    linga_devanagari: Literal["पुल्लिङ्ग", "स्त्रीलिङ्ग", "नपुंसकलिङ्ग"] = Field(description="Gender in Devanagari")

    vachana: Literal["EKAVACHANA", "DVIVACHANA", "BAHUVACHANA"] = Field(
        description="Number classification based on scaling/clusters")
    vachana_devanagari: Literal["एकवचन", "द्विवचन", "बहुवचन"] = Field(description="Number in Devanagari")

    # 2. Operational Quality & Taxonomy
    gana_key: str = Field(
        description="The exact database Gaṇa key (e.g., 'relational_persistence_gana', 'compute_virtualization_gana') selected strictly from the provided Gaṇapāṭha list."
    )
    primary_guna: str = Field(description="Primary quality (e.g., 'JÑANA_GUNA', 'STHAIRYA_GUNA')")
    primary_guna_devanagari: str = Field(description="Primary quality in Devanagari (e.g., 'ज्ञानगुण', 'स्थैर्यगुण')")
    secondary_gunas: List[str] = Field(description="Technical operational tags (e.g., ['STATEFUL', 'TRANSACTIONAL'])")

    # 3. Execution Action (The Verb)
    dhatu_root: str = Field(
        description="ASCII SLP1 verbal root for the primary operational action (e.g., 'parīkṣ', 'likh')")
    dhatu_devanagari: str = Field(description="Verbal root in Devanagari (e.g., 'परीक्ष्', 'लिख्')")
    dhatu_label: str = Field(description="English meaning of the verbal root (e.g., 'To Inspect', 'To Write')")

    action_command: str = Field(description="System directive mapping (e.g., 'EXECUTE_MYSQL_INSPECTION')")
    bound_tool: str = Field(description="The internal python function/tool to bind to (e.g., 'mysql_health_checker')")

    karaka_role: Literal["karta", "karma", "karanam", "sampradana", "apadana", "adhikarana"] = Field(
        description="Grammatical role of the CI in relation to the action")
    karaka_devanagari: Literal["कर्ता", "कर्म", "करणम्", "सम्प्रदान", "अपादान", "अधिकरण"] = Field(
        description="Grammatical role in Devanagari")


@register_model
class GaṇaClassificationResponse(BaseModel):
    category: Literal[
        "UNKNOWN_OR_NOVEL_FAULT",
        "NETWORK_CONNECTIVITY_FAULT",
        "RESOURCE_THROTTLING_CPU",
        "RESOURCE_THROTTLING_MEMORY",
        "DEPENDENCY_TIMEOUT",
        "CONFIGURATION_DRIFT"
    ] = Field(description="The precise Gana classification derived from the error logs.")
    confidence: float = Field(..., description="Confidence score between 0.0 and 1.0.")
    reasoning: str = Field(..., description="Technical justification for the classification.")

from pydantic import BaseModel, Field
from typing import List, Optional

@register_model
class SamjnaDefinitionItem(BaseModel):
    weight: float = Field(2.5, description="Rule weight multiplier for Ashtadhyayi engine matching")
    sutra_id: str = Field("1.1.60", description="Primary Ashtadhyayi Sūtra identifier")
    triggers: List[str] = Field(default_factory=list, description="Extracted dynamic keyword triggers")
    sample_error_lines: List[str] = Field(default_factory=list, description="Raw log trace evidence lines persisted into JSONB")
    fault_pattern: str = Field("unknown_fault_pattern", description="Standardized fault pattern identifier")
    governance_tier: str = Field("AUTONOMOUS_AIOPS_HOTFIX", description="Execution governance tier")
    action_directive: str = Field("EXECUTE_CODE_INSPECTION", description="System recovery directive")

@register_model
class SamjnaEnrichmentContract(BaseModel):
    name: str = Field("unknown_fault", description="ASCII snake_case term identifier")
    term: str = Field("unknown_fault", description="Primary term key matching database schema")
    title: str = Field("Unknown System Fault (unknown_fault_bhaṅgaḥ)", description="Display title with Devanagari/pada suffix")
    description: str = Field("Auto-discovered fault pattern synthesized from production logs.", description="Formal technical description")
    pada: str = Field("unknown_fault_bhaṅgaḥ", description="Phonetic Pāṇinian pada")
    gana_key: Optional[str] = Field("unknown_or_novel_fault", description="Bound database Gaṇa key")  # 👈 REQUIRED FIELD
    primary_sutra_id: str = Field("1.1.60", description="Primary Sūtra ID")
    definitions_payload: List[SamjnaDefinitionItem] = Field(default_factory=list, description="JSONB array of definition rules")




@register_model
class LLMClassificationContract(BaseModel):
    doc_type: str = Field(...,
                          description="Canonical document or purpose category (e.g., 'invoice', 'identity_document', 'bank_statement', 'payslip', 'generic_document')")
    confidence: float = Field(0.85, description="Model classification confidence score between 0.0 and 1.0")
    pratipadika_key: str = Field("sāmānya_yantra", description="ASCII SLP1 Sanskrit noun stem representation")
    sutra_id: str = Field("1.1.1", description="Primary Ashtadhyayi Sūtra identifier")
    reason: str = Field(..., description="Technical justification for the classification")