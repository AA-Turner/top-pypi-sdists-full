from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from ..base import ApiModel, JsonValue
from ..openapi_generated.graph.models.provider_search_request import ProviderSearchRequest
from ..openapi_generated.graph.models.health_plan_search_request import HealthPlanSearchRequest
from ..openapi_generated.graph.models.document_summary_search_request import DocumentSummarySearchRequest
from ..openapi_generated.graph.models.medical_concept_search_request import MedicalConceptSearchRequest

# ─── Shared ───────────────────────────────────────────────────────────────


@dataclass
class CypherQueryRequest(ApiModel):
    query: str
    params: dict[str, Any] = field(default_factory=dict)
    limit: int = 50
    rag: bool = False


@dataclass
class CypherQueryResponse(ApiModel):
    results: list[dict[str, Any]] = field(default_factory=list)
    total: int = 0
    execution_time_ms: Optional[float] = None


# ─── Providers ────────────────────────────────────────────────────────────


@dataclass
class ProviderSummary(ApiModel):
    npi: str
    name: str
    specialty: Optional[str] = None
    specialty_code: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    phone: Optional[str] = None
    score: Optional[float] = None


@dataclass
class ProviderSearchResponse(ApiModel):
    providers: list[ProviderSummary] = field(default_factory=list)
    total: int = 0
    request: Optional[ProviderSearchRequest] = None


# ─── Health Plans ─────────────────────────────────────────────────────────


@dataclass
class HealthPlanSummary(ApiModel):
    plan_id: str
    name: str
    network: Optional[str] = None
    network_id: Optional[str] = None
    issuer: Optional[str] = None
    state: Optional[str] = None
    plan_type: Optional[str] = None
    score: Optional[float] = None


@dataclass
class HealthPlanSearchResponse(ApiModel):
    plans: list[HealthPlanSummary] = field(default_factory=list)
    total: int = 0
    request: Optional[HealthPlanSearchRequest] = None


# ─── Document Summaries ───────────────────────────────────────────────────


@dataclass
class DocumentSummary(ApiModel):
    doc_id: str
    title: str
    doc_type: str
    summary: Optional[str] = None
    source_url: Optional[str] = None
    published_date: Optional[str] = None
    score: Optional[float] = None


@dataclass
class DocumentSummarySearchResponse(ApiModel):
    documents: list[DocumentSummary] = field(default_factory=list)
    total: int = 0
    request: Optional[DocumentSummarySearchRequest] = None


# ─── Medical Concepts ───────────────────────────────────────────────────

MedicalConceptVocabulary = Literal["SNOMED", "RXNORM", "MESH", "ICD10CM", "ICD10PCS", "HCPCS"]
MedicalConceptRelationshipDirection = Literal["outgoing", "incoming", "both"]
MedicalConceptRelationshipType = Literal[
    "IS_A",
    "FINDING_SITE",
    "CAUSATIVE_AGENT",
    "ASSOCIATED_MORPHOLOGY",
    "METHOD",
    "HAS_DOSE_FORM",
    "HAS_ACTIVE_INGREDIENT",
    "HAS_FOCUS",
    "PATHOLOGICAL_PROCESS",
    "INTERPRETS",
    "OCCURRENCE",
    "PROCEDURE_SITE_DIRECT",
    "PROCEDURE_SITE_INDIRECT",
    "USING_DEVICE",
    "USING_SUBSTANCE",
    "HAS_INTERPRETATION",
    "ASSOCIATED_WITH",
    "AFTER",
    "DUE_TO",
    "TEMPORALLY_RELATED_TO",
    "ONSET",
    "SEVERITY",
    "FINDING_CONTEXT",
    "TEMPORAL_CONTEXT",
    "SUBJECT_RELATIONSHIP_CONTEXT",
    "EPISODICITY",
    "CHARACTERIZES",
    "REVISION_STATUS",
    "HAS_INGREDIENT",
    "HAS_PRECISE_INGREDIENT",
    "HAS_BRAND_NAME",
    "BROADER",
]



@dataclass
class MedicalConcept(ApiModel):
    id: Optional[str] = None
    code: Optional[str] = None
    vocabulary: Optional[str] = None
    sctid: Optional[str] = None
    preferred_term: Optional[str] = None
    synonyms: list[str] = field(default_factory=list)
    fsn: Optional[str] = None
    semantic_tag: Optional[str] = None
    tty: Optional[str] = None
    top_category: Optional[JsonValue] = None
    module_id: Optional[str] = None
    definition_status: Optional[str] = None
    effective_time: Optional[str] = None
    active: Optional[bool] = None
    definition: Optional[str] = None
    # Every code set (ICD-10-CM, ICD-10-PCS, HCPCS Level II)
    release: Optional[str] = None
    level: Optional[str] = None
    short_title: Optional[str] = None
    # ICD-10-CM and ICD-10-PCS: valid for submission on a claim (False for the headers above the codes)
    billable: Optional[bool] = None
    # ICD-10-CM: the chapter number (its title is top_category) and the tabular list's notes
    chapter: Optional[str] = None
    inclusion_terms: Optional[list[str]] = None
    includes: Optional[list[str]] = None
    excludes1: Optional[list[str]] = None
    excludes2: Optional[list[str]] = None
    code_first: Optional[list[str]] = None
    use_additional_code: Optional[list[str]] = None
    code_also: Optional[list[str]] = None
    notes: Optional[list[str]] = None
    # ICD-10-PCS (section: also the HCPCS letter series of a code); axes: the seven characters as "Title: Label"
    section: Optional[str] = None
    body_system: Optional[str] = None
    operation: Optional[str] = None
    axes: Optional[list[str]] = None
    # HCPCS Level II
    coverage_code: Optional[str] = None
    coverage: Optional[str] = None
    betos: Optional[str] = None
    action_code: Optional[str] = None
    added_date: Optional[str] = None
    action_effective_date: Optional[str] = None
    termination_date: Optional[str] = None
    score: Optional[float] = None


@dataclass
class MedicalConceptSearchResponse(ApiModel):
    concepts: list[MedicalConcept] = field(default_factory=list)
    total: int = 0
    request: Optional[MedicalConceptSearchRequest] = None


@dataclass
class MedicalConceptFacetedSearchQuery(ApiModel):
    q: Optional[str] = None
    vocabulary: Optional[MedicalConceptVocabulary] = None
    semantic_tag: Optional[str] = None
    tty: Optional[str] = None
    top_category: Optional[str] = None
    active: Optional[bool] = None
    module_id: Optional[str] = None
    billable: Optional[bool] = None
    level: Optional[str] = None
    code: Optional[str] = None
    sctid: Optional[str] = None
    limit: int = 20
    offset: int = 0


@dataclass
class MedicalConceptListQuery(ApiModel):
    id: Optional[str] = None
    code: Optional[str] = None
    sctid: Optional[str] = None
    q: Optional[str] = None
    vocabulary: Optional[MedicalConceptVocabulary] = None
    semantic_tag: Optional[str] = None
    tty: Optional[str] = None
    active: Optional[bool] = None
    limit: int = 100
    offset: int = 0


@dataclass
class MedicalConceptReference(ApiModel):
    id: Optional[str] = None
    code: Optional[str] = None
    vocabulary: Optional[str] = None
    preferred_term: Optional[str] = None
    sctid: Optional[str] = None


@dataclass
class MedicalConceptAttribute(MedicalConceptReference):
    type: str = ""
    type_key: Optional[str] = None
    group: Optional[int] = None


@dataclass
class MedicalConceptRelationships(ApiModel):
    parents: list[MedicalConceptReference] = field(default_factory=list)
    children: list[MedicalConceptReference] = field(default_factory=list)
    attributes: list[MedicalConceptAttribute] = field(default_factory=list)


@dataclass
class MedicalConceptDetailsResponse(ApiModel):
    concept: Optional[MedicalConcept] = None
    relationships: Optional[MedicalConceptRelationships] = None


@dataclass
class MedicalConceptRelationshipsQuery(ApiModel):
    direction: Optional[MedicalConceptRelationshipDirection] = None
    type: Optional[MedicalConceptRelationshipType] = None
    target_vocabulary: Optional[MedicalConceptVocabulary] = None
    limit: int = 100
    offset: int = 0


@dataclass
class MedicalConceptRelationship(ApiModel):
    source_id: Optional[str] = None
    source_term: Optional[str] = None
    type: str = ""
    type_key: Optional[str] = None
    group: Optional[int] = None
    destination_id: Optional[str] = None
    destination_term: Optional[str] = None
    destination_vocabulary: Optional[str] = None


@dataclass
class MedicalConceptHierarchyQuery(ApiModel):
    max_depth: int = 5
    limit: int = 100


@dataclass
class MedicalConceptHierarchyNode(MedicalConceptReference):
    depth: int = 0


@dataclass
class MedicalConceptVocabularyCount(ApiModel):
    vocabulary: str = ""
    concept_count: int = 0


# ─── Diagnostic Tests ─────────────────────────────────────────────────────

DiagnosticTestComplexity = Literal["WAIVED", "MODERATE", "HIGH"]


@dataclass
class DiagnosticTest(ApiModel):
    test_id: Optional[str] = None
    name: Optional[str] = None
    manufacturer: Optional[str] = None
    complexity: Optional[str] = None
    specialty: Optional[str] = None
    specialty_id: Optional[str] = None
    analyte_id: Optional[str] = None
    test_system_id: Optional[str] = None


@dataclass
class DiagnosticTestSearchQuery(ApiModel):
    q: Optional[str] = None
    page: int = 0
    hits_per_page: int = 20
    complexity: Optional[DiagnosticTestComplexity] = None
    specialty: Optional[str] = None
    analyte_id: Optional[str] = None


@dataclass
class DiagnosticTestSearchResponse(ApiModel):
    tests: list[DiagnosticTest] = field(default_factory=list)
    total: int = 0
    request: Optional[DiagnosticTestSearchQuery] = None


@dataclass
class DiagnosticTestListQuery(ApiModel):
    analyte_id: Optional[str] = None
    specialty_id: Optional[str] = None
    complexity: Optional[DiagnosticTestComplexity] = None
    manufacturer: Optional[str] = None
    q: Optional[str] = None
    limit: int = 50
    offset: int = 0


@dataclass
class DiagnosticSpecialtyCount(ApiModel):
    specialty: str = ""
    specialty_id: Optional[str] = None
    test_count: int = 0


@dataclass
class DiagnosticDimensionQuery(ApiModel):
    limit: int = 50
    offset: int = 0


@dataclass
class DiagnosticAnalyte(ApiModel):
    analyte_id: Optional[str] = None
    name: Optional[str] = None


@dataclass
class DiagnosticAnalyteDetailsResponse(ApiModel):
    analyte: Optional[DiagnosticAnalyte] = None
    tests: list[DiagnosticTest] = field(default_factory=list)


@dataclass
class DiagnosticTestSystem(ApiModel):
    test_system_id: Optional[str] = None
    name: Optional[str] = None
    manufacturer: Optional[str] = None


@dataclass
class DiagnosticTestSystemDetailsResponse(ApiModel):
    test_system: Optional[DiagnosticTestSystem] = None
    tests: list[DiagnosticTest] = field(default_factory=list)


DiagnosticTestRelationshipDirection = Literal["outgoing", "incoming", "both"]


@dataclass
class DiagnosticTestRelationshipsQuery(ApiModel):
    direction: Optional[DiagnosticTestRelationshipDirection] = None
    type: Optional[str] = None
    limit: int = 50
    offset: int = 0


@dataclass
class DiagnosticTestRelationship(ApiModel):
    source_id: Optional[str] = None
    type: str = ""
    destination_id: Optional[str] = None
    destination_label: Optional[str] = None


# ─── Graph RAG ──────────────────────────────────────────────────────────


@dataclass
class GraphRagCitation(ApiModel):
    npi: Optional[str] = None
    name: Optional[str] = None
    specialty: Optional[str] = None
    plan_id: Optional[str] = None
    issuer: Optional[str] = None
    type: Optional[str] = None
    doc_id: Optional[str] = None
    title: Optional[str] = None
    doc_type: Optional[str] = None
    id: Optional[str] = None
    code: Optional[str] = None
    vocabulary: Optional[str] = None
    sctid: Optional[str] = None
    preferred_term: Optional[str] = None
    semantic_tag: Optional[str] = None
    tty: Optional[str] = None
    score: Optional[float] = None
    row: Optional[dict[str, JsonValue]] = None


@dataclass
class GraphRagResponse(ApiModel):
    question: str = ""
    answer: str = ""
    citations: list[GraphRagCitation] = field(default_factory=list)
    context_count: int = 0
    model: str = ""


# ─── Policy Documents ─────────────────────────────────────────────────────


@dataclass
class PolicyDocument(ApiModel):
    id: str
    title: str
    network_id: Optional[str] = None
    type: Optional[str] = None
    content: Optional[str] = None
    content_excerpt: Optional[str] = None
    payer: Optional[str] = None
    payer_key: Optional[str] = None
    parent: Optional[str] = None
    source_url: Optional[str] = None
    source_page: Optional[str] = None
    wasabi_key: Optional[str] = None
    filename: Optional[str] = None
    content_type: Optional[str] = None
    bytes: Optional[int] = None
    sha256: Optional[str] = None
    page_count: Optional[int] = None
    char_count: Optional[int] = None
    policy_number: Optional[str] = None
    policy_type: Optional[str] = None
    extracted_at: Optional[str] = None
    extract_error: Optional[str] = None
    truncated: Optional[bool] = None
    score: Optional[float] = None


@dataclass
class PolicyDocumentListQuery(ApiModel):
    network_id: Optional[str] = None
    title: Optional[str] = None
    type: Optional[str] = None
    payer_key: Optional[str] = None
    policy_type: Optional[str] = None
    include_content: bool = False
    limit: int = 50
    offset: int = 0


@dataclass
class PolicyDocumentSearchQuery(ApiModel):
    q: str = ""
    network_id: Optional[str] = None
    limit: int = 50
    offset: int = 0


# ─── Vector search (Milvus) ───────────────────────────────────────────────
#
# Semantic retrieval over document chunks: the query is embedded server-side
# with the same model the collection was loaded with and ranked by cosine
# similarity, so a question can match a document it shares no words with.
#
# Two collections, kept physically separate by the ingest pipeline: the
# documents corpus (MedlinePlus consumer health topics) and the policies
# corpus (payer medical policies + clinical guidelines). The policies corpus
# is partitioned by ``payer_key``, and reading it REQUIRES one -- a search of
# it only ever returns a single payer's policies.


@dataclass
class VectorSearchRequest(ApiModel):
    q: str = ""
    collection: Optional[str] = None
    #: Payer registry slug ("cigna", "aetna", ...). Required for the
    #: payer-policy collection, which is partitioned by payer.
    payer_key: Optional[str] = None
    collection_group: Optional[str] = None
    source: Optional[str] = None
    language: Optional[str] = None
    #: Stedi payer id; narrower than payer_key and only resolved for some payers.
    network_id: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    top_k: int = 10


@dataclass
class VectorSearchHit(ApiModel):
    #: Chunk primary key, "<doc_id>#<chunk_index>".
    id: str = ""
    #: Cosine similarity to the query; higher is closer.
    score: Optional[float] = None
    doc_id: Optional[str] = None
    source: Optional[str] = None
    collection_group: Optional[str] = None
    language: Optional[str] = None
    title: Optional[str] = None
    url: Optional[str] = None
    network_id: Optional[str] = None
    payer_key: Optional[str] = None
    chunk_index: Optional[int] = None
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    text: Optional[str] = None


@dataclass
class VectorSearchResponse(ApiModel):
    query: str = ""
    collection: str = ""
    #: The Milvus filter expression the scoping parameters produced.
    filter: str = ""
    embedding_model: str = ""
    count: int = 0
    hits: list[VectorSearchHit] = field(default_factory=list)


@dataclass
class VectorCollection(ApiModel):
    collection: str = ""
    #: Which corpus this collection holds: "documents" or "policies".
    role: str = ""
    chunk_count: int = 0
    #: Vector width. Must equal the query embedding's width or search cannot work.
    dimension: Optional[int] = None
    metric_type: Optional[str] = None
    #: When true, every read of this collection must supply payer_key.
    partitioned_by_payer: bool = False
    available: bool = False
    detail: Optional[str] = None


@dataclass
class ListVectorCollectionsResponse(ApiModel):
    collections: list[VectorCollection] = field(default_factory=list)
    embedding_model: str = ""
    total: int = 0


@dataclass
class VectorDocumentChunksQuery(ApiModel):
    collection: Optional[str] = None
    #: Required when reading from the payer-policy collection.
    payer_key: Optional[str] = None
    limit: int = 100


@dataclass
class GetVectorDocumentChunksResponse(ApiModel):
    doc_id: str = ""
    collection: str = ""
    title: Optional[str] = None
    url: Optional[str] = None
    source: Optional[str] = None
    collection_group: Optional[str] = None
    language: Optional[str] = None
    payer_key: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    chunk_count: int = 0
    #: Ordered by chunk_index; concatenating them reconstructs the embedded body.
    chunks: list[VectorSearchHit] = field(default_factory=list)
