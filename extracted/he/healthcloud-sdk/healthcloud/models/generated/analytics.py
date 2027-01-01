"""Analytics API (platform admin, read-only) models.

Mirrors contracts/generated/analytics/openapi.json. Every operation needs a Tenant Admin token for the platform
tenant. Every list is ``{items, total, limit, offset}``; ``limit`` is capped server-side at 100.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from ..base import ApiModel

# ─── Shared ───────────────────────────────────────────────────────────────


@dataclass
class AnalyticsPageQuery(ApiModel):
    limit: Optional[int] = None
    offset: Optional[int] = None


@dataclass
class AnalyticsPayerRef(ApiModel):
    payer_id: str = ""
    name: Optional[str] = None


@dataclass
class AnalyticsPayerGroupRef(ApiModel):
    key: str = ""
    name: Optional[str] = None


# ─── Payers ───────────────────────────────────────────────────────────────


@dataclass
class AnalyticsPayerListQuery(AnalyticsPageQuery):
    q: Optional[str] = None
    state: Optional[str] = None
    type: Optional[str] = None


@dataclass
class AnalyticsPayerSummary(ApiModel):
    payer_id: str = ""
    name: str = ""
    slug: Optional[str] = None
    website: Optional[str] = None
    segments: list[str] = field(default_factory=list)
    group: Optional[AnalyticsPayerGroupRef] = None
    states: list[str] = field(default_factory=list)
    plans: int = 0
    networks: int = 0


@dataclass
class AnalyticsListPayersResponse(ApiModel):
    items: list[AnalyticsPayerSummary] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsPayerStateStats(ApiModel):
    state: str = ""
    plans: int = 0
    networks: int = 0


@dataclass
class AnalyticsPayerDataReadiness(ApiModel):
    has_plans: bool = False
    has_networks: bool = False
    has_providers: bool = False
    has_eligibility: bool = False
    plans_without_network: int = 0
    has_formularies: bool = False


@dataclass
class AnalyticsPayerStats(ApiModel):
    plans: int = 0
    networks: int = 0
    providers: int = 0
    formularies: int = 0
    plans_with_formulary: int = 0
    per_state: list[AnalyticsPayerStateStats] = field(default_factory=list)
    readiness: Optional[AnalyticsPayerDataReadiness] = None


@dataclass
class AnalyticsPayerDetail(AnalyticsPayerSummary):
    stedi_id: Optional[str] = None
    stedi_edi_payer_id: Optional[str] = None
    stedi_eligibility: Any = None
    summary: Optional[AnalyticsPayerStats] = None


# ─── Plans ────────────────────────────────────────────────────────────────


@dataclass
class AnalyticsPlanListQuery(AnalyticsPageQuery):
    q: Optional[str] = None
    payer: Optional[str] = None
    state: Optional[str] = None
    plan_year: Optional[str] = None
    metal_tier: Optional[str] = None
    plan_type: Optional[str] = None
    segment: Optional[str] = None
    network: Optional[str] = None


@dataclass
class AnalyticsPlanSummary(ApiModel):
    id: str = ""
    plan_id: str = ""
    name: str = ""
    state: Optional[str] = None
    plan_year: Optional[int] = None
    segment: Optional[str] = None
    plan_type: Optional[str] = None
    metal_tier: Optional[str] = None
    issuer: Optional[str] = None
    payer_id: Optional[str] = None
    premium_comparable_usd: Optional[float] = None


@dataclass
class AnalyticsListPlansResponse(ApiModel):
    items: list[AnalyticsPlanSummary] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsPlanNetworkRef(ApiModel):
    id: str = ""
    network_id: str = ""
    name: Optional[str] = None
    kind: Optional[str] = None
    providers: int = 0
    basis: Optional[str] = None
    confidence: Optional[str] = None


@dataclass
class AnalyticsFormularySummary(ApiModel):
    """A plan's drug formulary as the state build loaded it."""

    id: str = ""
    formulary_id: Optional[str] = None
    name: Optional[str] = None
    state: Optional[str] = None
    plan_year: Optional[int] = None
    market: Optional[str] = None
    source: Optional[str] = None
    source_file: Optional[str] = None
    has_drug_list: bool = False
    drug_count: int = 0
    drugs_by_tier: dict[str, int] = field(default_factory=dict)
    prior_authorization_count: int = 0
    step_therapy_count: int = 0
    quantity_limit_count: int = 0
    plan_count: int = 0
    mapping_issues: list[str] = field(default_factory=list)


@dataclass
class AnalyticsPlanDetail(ApiModel):
    id: str = ""
    plan_id: str = ""
    name: str = ""
    properties: dict[str, Any] = field(default_factory=dict)
    payer: Optional[AnalyticsPayerRef] = None
    networks: list[AnalyticsPlanNetworkRef] = field(default_factory=list)
    formulary: Optional[AnalyticsFormularySummary] = None


@dataclass
class AnalyticsFormularyDrug(ApiModel):
    rxcui: str = ""
    name: Optional[str] = None
    ingredient: Optional[str] = None
    concept_id: Optional[str] = None
    tier: Optional[int] = None
    tier_label: Optional[str] = None
    tier_class: Optional[str] = None
    prior_authorization: bool = False
    step_therapy: bool = False
    quantity_limit: bool = False
    quantity_limit_amount: Optional[float] = None
    quantity_limit_days: Optional[int] = None


@dataclass
class AnalyticsPlanFormularyQuery(AnalyticsPageQuery):
    q: Optional[str] = None
    tier: Optional[str] = None
    prior_authorization: Optional[bool] = None
    step_therapy: Optional[bool] = None
    quantity_limit: Optional[bool] = None


@dataclass
class AnalyticsListPlanFormularyResponse(ApiModel):
    """The plan's formulary summary with one page of its drugs; ``formulary`` is None when the plan has none."""

    formulary: Optional[AnalyticsFormularySummary] = None
    items: list[AnalyticsFormularyDrug] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsDrugCostShare(ApiModel):
    source: Optional[str] = None
    tier: Optional[int] = None
    tier_label: Optional[str] = None
    tier_class: Optional[str] = None
    channel: Optional[str] = None
    pharmacy_type: Optional[str] = None
    mail_order: Optional[bool] = None
    kind: Optional[str] = None
    cost_text: Optional[str] = None
    copay_usd: Optional[float] = None
    coinsurance_pct: Optional[float] = None
    coinsurance_rate: Optional[float] = None
    copay_option: Optional[str] = None
    coinsurance_option: Optional[str] = None


@dataclass
class AnalyticsPlanCostSharesQuery(AnalyticsPageQuery):
    tier: Optional[str] = None
    source: Optional[str] = None


@dataclass
class AnalyticsListDrugCostSharesResponse(ApiModel):
    items: list[AnalyticsDrugCostShare] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


# ─── Networks and states ──────────────────────────────────────────────────


@dataclass
class AnalyticsNetworkListQuery(AnalyticsPageQuery):
    q: Optional[str] = None
    payer: Optional[str] = None
    state: Optional[str] = None
    kind: Optional[str] = None


@dataclass
class AnalyticsNetworkSummary(ApiModel):
    id: str = ""
    network_id: str = ""
    name: Optional[str] = None
    state: Optional[str] = None
    kind: Optional[str] = None
    source: Optional[str] = None
    providers: int = 0
    plans: int = 0
    payers: list[AnalyticsPayerRef] = field(default_factory=list)


@dataclass
class AnalyticsListNetworksResponse(ApiModel):
    items: list[AnalyticsNetworkSummary] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsStateListQuery(AnalyticsPageQuery):
    q: Optional[str] = None


@dataclass
class AnalyticsStateSummary(ApiModel):
    code: str = ""
    payers: int = 0
    plans: int = 0
    networks: int = 0
    last_run: Optional[str] = None


@dataclass
class AnalyticsListStatesResponse(ApiModel):
    items: list[AnalyticsStateSummary] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


# ─── Providers ────────────────────────────────────────────────────────────


@dataclass
class AnalyticsProviderListQuery(AnalyticsPageQuery):
    q: Optional[str] = None
    specialty: Optional[str] = None
    state: Optional[str] = None
    network: Optional[str] = None


@dataclass
class AnalyticsProviderSummary(ApiModel):
    npi: str = ""
    name: str = ""
    entity_type: Optional[str] = None
    credential: Optional[str] = None
    specialty: Optional[str] = None
    specialty_code: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


@dataclass
class AnalyticsListProvidersResponse(ApiModel):
    items: list[AnalyticsProviderSummary] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsProviderSpecialty(ApiModel):
    code: str = ""
    name: Optional[str] = None
    classification: Optional[str] = None
    primary: bool = False


@dataclass
class AnalyticsProviderLocation(ApiModel):
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None


@dataclass
class AnalyticsProviderNetworkRef(ApiModel):
    id: str = ""
    network_id: str = ""
    name: Optional[str] = None
    state: Optional[str] = None
    payers: list[AnalyticsPayerRef] = field(default_factory=list)


@dataclass
class AnalyticsProviderPlanLink(AnalyticsPlanSummary):
    network_graph_id: str = ""
    network: Optional[str] = None
    basis: Optional[str] = None
    confidence: Optional[str] = None


@dataclass
class AnalyticsProviderDetail(AnalyticsProviderSummary):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    organization_name: Optional[str] = None
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    postal_code: Optional[str] = None
    primary_taxonomy_code: Optional[str] = None
    specialties: list[AnalyticsProviderSpecialty] = field(default_factory=list)
    locations: list[AnalyticsProviderLocation] = field(default_factory=list)
    networks: list[AnalyticsProviderNetworkRef] = field(default_factory=list)
    states: list[str] = field(default_factory=list)
    plans: list[AnalyticsProviderPlanLink] = field(default_factory=list)
    plans_truncated: bool = False


# ─── Medical concepts ─────────────────────────────────────────────────────

AnalyticsRelationshipDirection = Literal["outgoing", "incoming", "both"]


@dataclass
class AnalyticsMedicalConceptListQuery(AnalyticsPageQuery):
    q: Optional[str] = None
    vocabulary: Optional[str] = None
    semantic_tag: Optional[str] = None
    active: Optional[bool] = None


@dataclass
class AnalyticsMedicalConceptSummary(ApiModel):
    id: str = ""
    code: Optional[str] = None
    vocabulary: Optional[str] = None
    preferred_term: Optional[str] = None
    fsn: Optional[str] = None
    semantic_tag: Optional[str] = None
    tty: Optional[str] = None
    active: Optional[bool] = None


@dataclass
class AnalyticsListMedicalConceptsResponse(ApiModel):
    items: list[AnalyticsMedicalConceptSummary] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsVocabularyCount(ApiModel):
    vocabulary: str = ""
    concept_count: int = 0


@dataclass
class AnalyticsListVocabulariesResponse(ApiModel):
    items: list[AnalyticsVocabularyCount] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsMedicalConceptDetail(ApiModel):
    concept: dict[str, Any] = field(default_factory=dict)
    parents: list[dict[str, Any]] = field(default_factory=list)
    children: list[dict[str, Any]] = field(default_factory=list)
    attributes: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class AnalyticsConceptRelationshipsQuery(AnalyticsPageQuery):
    direction: Optional[AnalyticsRelationshipDirection] = None
    type: Optional[str] = None
    target_vocabulary: Optional[str] = None


@dataclass
class AnalyticsConceptRelationship(ApiModel):
    source_id: Optional[str] = None
    source_term: Optional[str] = None
    type: str = ""
    type_key: Optional[str] = None
    group: Optional[int] = None
    destination_id: Optional[str] = None
    destination_term: Optional[str] = None
    destination_vocabulary: Optional[str] = None


@dataclass
class AnalyticsListConceptRelationshipsResponse(ApiModel):
    items: list[AnalyticsConceptRelationship] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


@dataclass
class AnalyticsConceptHierarchyQuery(AnalyticsPageQuery):
    max_depth: Optional[int] = None


@dataclass
class AnalyticsConceptHierarchyNode(ApiModel):
    id: Optional[str] = None
    code: Optional[str] = None
    vocabulary: Optional[str] = None
    preferred_term: Optional[str] = None
    depth: int = 0


@dataclass
class AnalyticsListConceptHierarchyResponse(ApiModel):
    items: list[AnalyticsConceptHierarchyNode] = field(default_factory=list)
    total: int = 0
    limit: int = 0
    offset: int = 0


# ─── Platform dashboard ───────────────────────────────────────────────────
# Snapshots cached server-side in Aurora (core and patients 24 h, health 15 min) and regenerated daily. Every snapshot
# carries generated_at, expires_at, cached, environment and unavailable (sections whose store could not be read).


@dataclass
class AnalyticsDashboardQuery(ApiModel):
    refresh: Optional[bool] = None


@dataclass
class AnalyticsDashboardKpi(ApiModel):
    key: str = ""
    label: str = ""
    value: int = 0
    previous: Optional[int] = None
    source: str = ""


@dataclass
class AnalyticsDashboardDailyCount(ApiModel):
    day: str = ""
    count: int = 0


@dataclass
class AnalyticsDashboardKeyCount(ApiModel):
    key: str = ""
    count: int = 0


@dataclass
class AnalyticsDashboardTenantStats(ApiModel):
    total: int = 0
    active: int = 0
    pending: int = 0
    suspended: int = 0
    other: int = 0
    by_storage: list[AnalyticsDashboardKeyCount] = field(default_factory=list)
    by_kind: list[AnalyticsDashboardKeyCount] = field(default_factory=list)
    created_last_7_days: int = 0
    created_last_30_days: int = 0
    daily_created: list[AnalyticsDashboardDailyCount] = field(default_factory=list)
    platform_admins: int = 0
    tenant_admins: int = 0


@dataclass
class AnalyticsDashboardProviderStats(ApiModel):
    pending_review: int = 0
    approved_virtual_practice: int = 0
    approved_marketplace: int = 0
    rejected: int = 0
    revoked: int = 0
    in_progress: int = 0
    total: int = 0
    oldest_pending_at: Optional[str] = None
    tenants_with_providers: int = 0
    daily_applications: list[AnalyticsDashboardDailyCount] = field(default_factory=list)
    daily_reviews: list[AnalyticsDashboardDailyCount] = field(default_factory=list)


@dataclass
class AnalyticsDashboardDirectoryStats(ApiModel):
    payers: int = 0
    plans: int = 0
    networks: int = 0
    states: int = 0
    providers: int = 0
    formularies: int = 0
    medical_concepts: int = 0
    vocabularies: list[AnalyticsVocabularyCount] = field(default_factory=list)
    catalog_items: int = 0
    test_profiles: int = 0


@dataclass
class AnalyticsDashboardStateCoverage(ApiModel):
    code: str = ""
    payers: int = 0
    plans: int = 0
    networks: int = 0
    plans_with_network: int = 0
    plans_with_formulary: int = 0
    loaded_at: Optional[str] = None


@dataclass
class AnalyticsDashboardReadiness(ApiModel):
    key: str = ""
    label: str = ""
    complete: int = 0
    total: int = 0
    percent: float = 0.0
    detail: str = ""


@dataclass
class AnalyticsDashboardPayerRow(ApiModel):
    payer_id: str = ""
    name: str = ""
    plans: int = 0
    networks: int = 0
    states: list[str] = field(default_factory=list)
    has_providers: bool = False
    has_formulary: bool = False
    has_eligibility: bool = False


@dataclass
class AnalyticsDashboardAttentionItem(ApiModel):
    key: str = ""
    severity: str = ""  # high, medium or low
    title: str = ""
    detail: str = ""
    count: int = 0
    destination: str = ""


@dataclass
class AnalyticsDashboardActivity(ApiModel):
    at: str = ""
    kind: str = ""  # provider_review or account_created
    action: str = ""
    actor: Optional[str] = None
    entity: str = ""
    tenant_id: Optional[str] = None
    result: Optional[str] = None


@dataclass
class AnalyticsPlatformDashboard(ApiModel):
    """``GET /analytics/dashboard``: tenants, providers, payer graph, concepts, catalog, readiness and activity."""

    generated_at: str = ""
    expires_at: str = ""
    cached: bool = False
    environment: str = ""
    unavailable: list[str] = field(default_factory=list)
    kpis: list[AnalyticsDashboardKpi] = field(default_factory=list)
    tenants: AnalyticsDashboardTenantStats = field(default_factory=AnalyticsDashboardTenantStats)
    providers: AnalyticsDashboardProviderStats = field(default_factory=AnalyticsDashboardProviderStats)
    directory: AnalyticsDashboardDirectoryStats = field(default_factory=AnalyticsDashboardDirectoryStats)
    states: list[AnalyticsDashboardStateCoverage] = field(default_factory=list)
    readiness: list[AnalyticsDashboardReadiness] = field(default_factory=list)
    top_payers: list[AnalyticsDashboardPayerRow] = field(default_factory=list)
    attention: list[AnalyticsDashboardAttentionItem] = field(default_factory=list)
    activity: list[AnalyticsDashboardActivity] = field(default_factory=list)


@dataclass
class AnalyticsDashboardTenantPatients(ApiModel):
    tenant_id: str = ""
    name: Optional[str] = None
    patients: int = 0


@dataclass
class AnalyticsDashboardSkippedTenant(ApiModel):
    tenant_id: str = ""
    reason: str = ""  # unsupported_storage, no_store, error or timeout


@dataclass
class AnalyticsPlatformDashboardPatients(ApiModel):
    """``GET /analytics/dashboard/patients``: the Patient count of each active tenant's FHIR store (store metrics).

    ``previous_total`` is set only when the snapshot about seven days earlier counted exactly the tenants counted now
    (``previous_comparison``: comparable, tenants_differ or no_history).
    """

    generated_at: str = ""
    expires_at: str = ""
    cached: bool = False
    environment: str = ""
    unavailable: list[str] = field(default_factory=list)
    total: int = 0
    previous_total: Optional[int] = None
    previous_comparison: str = "no_history"
    tenants_active: int = 0
    tenants_counted: int = 0
    by_tenant: list[AnalyticsDashboardTenantPatients] = field(default_factory=list)
    skipped: list[AnalyticsDashboardSkippedTenant] = field(default_factory=list)


@dataclass
class AnalyticsDashboardServiceHealth(ApiModel):
    """Counts are None when ``status`` is unavailable (CloudWatch did not return complete results)."""

    service: str = ""
    function: str = ""
    invocations: Optional[int] = None
    errors: Optional[int] = None
    throttles: Optional[int] = None
    error_rate: Optional[float] = None
    p95_ms: Optional[float] = None
    status: str = ""  # idle, healthy, degraded, failing or unavailable


@dataclass
class AnalyticsPlatformDashboardHealth(ApiModel):
    """``GET /analytics/dashboard/health``: per-API Lambda invocations, errors, throttles and p95 over 24 hours."""

    generated_at: str = ""
    expires_at: str = ""
    cached: bool = False
    environment: str = ""
    unavailable: list[str] = field(default_factory=list)
    window_hours: int = 24
    services: list[AnalyticsDashboardServiceHealth] = field(default_factory=list)
