from __future__ import annotations

from urllib.parse import quote

from ..config import Environment
from ..models.generated.analytics import (
    AnalyticsConceptHierarchyQuery,
    AnalyticsConceptRelationshipsQuery,
    AnalyticsDashboardQuery,
    AnalyticsListConceptHierarchyResponse,
    AnalyticsListConceptRelationshipsResponse,
    AnalyticsListDrugCostSharesResponse,
    AnalyticsListMedicalConceptsResponse,
    AnalyticsListNetworksResponse,
    AnalyticsListPayersResponse,
    AnalyticsListPlanFormularyResponse,
    AnalyticsListPlansResponse,
    AnalyticsListProvidersResponse,
    AnalyticsListStatesResponse,
    AnalyticsListVocabulariesResponse,
    AnalyticsMedicalConceptDetail,
    AnalyticsMedicalConceptListQuery,
    AnalyticsNetworkListQuery,
    AnalyticsPageQuery,
    AnalyticsPayerDetail,
    AnalyticsPayerListQuery,
    AnalyticsPlanCostSharesQuery,
    AnalyticsPlanDetail,
    AnalyticsPlanFormularyQuery,
    AnalyticsPlanListQuery,
    AnalyticsPlatformDashboard,
    AnalyticsPlatformDashboardHealth,
    AnalyticsPlatformDashboardPatients,
    AnalyticsProviderDetail,
    AnalyticsProviderListQuery,
    AnalyticsStateListQuery,
)
from .base import TypedClient


def _id(value: str) -> str:
    """One URL path segment: a plan or concept id has colons, which the API expects percent-encoded."""
    if not value:
        raise ValueError("A path id is required")
    return quote(value, safe="")


def _params(query: object | None) -> dict | None:
    return query.to_dict() if query is not None else None  # type: ignore[attr-defined]


class AnalyticsClient(TypedClient):
    """Service client for the HC Analytics API (platform admin, read-only).

    Every operation requires a Tenant Admin token for the platform tenant; any other caller gets a 401
    ``HealthCloudAPIError``. Every list returns ``items``, ``total``, ``limit`` and ``offset`` (``limit`` is capped at
    100 server-side). Unlike the other services there is no ``connect()``: the API serves no unauthenticated route.
    """

    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "analytics", access_token, timeout, base_url_override=base_url_override)

    # ─── Payers ─────────────────────────────────────────────────────────

    def list_payers(self, query: AnalyticsPayerListQuery | None = None) -> AnalyticsListPayersResponse:
        return self.model(AnalyticsListPayersResponse, self.get("/analytics/payers", params=_params(query)))

    def get_payer(self, payer_id: str) -> AnalyticsPayerDetail:
        return self.model(AnalyticsPayerDetail, self.get(f"/analytics/payers/{_id(payer_id)}"))

    def list_payer_plans(
        self, payer_id: str, query: AnalyticsPlanListQuery | None = None
    ) -> AnalyticsListPlansResponse:
        return self.model(
            AnalyticsListPlansResponse, self.get(f"/analytics/payers/{_id(payer_id)}/plans", params=_params(query))
        )

    def list_payer_networks(
        self, payer_id: str, query: AnalyticsNetworkListQuery | None = None
    ) -> AnalyticsListNetworksResponse:
        return self.model(
            AnalyticsListNetworksResponse,
            self.get(f"/analytics/payers/{_id(payer_id)}/networks", params=_params(query)),
        )

    def list_payer_providers(
        self, payer_id: str, query: AnalyticsProviderListQuery | None = None
    ) -> AnalyticsListProvidersResponse:
        return self.model(
            AnalyticsListProvidersResponse,
            self.get(f"/analytics/payers/{_id(payer_id)}/providers", params=_params(query)),
        )

    # ─── Plans ──────────────────────────────────────────────────────────

    def list_plans(self, query: AnalyticsPlanListQuery | None = None) -> AnalyticsListPlansResponse:
        return self.model(AnalyticsListPlansResponse, self.get("/analytics/plans", params=_params(query)))

    def get_plan(self, plan_id: str) -> AnalyticsPlanDetail:
        """``plan_id`` is the graph id (``<state>:<year>:<plan_id>``); its colons are percent-encoded for you."""
        return self.model(AnalyticsPlanDetail, self.get(f"/analytics/plans/{_id(plan_id)}"))

    def list_plan_formulary(
        self, plan_id: str, query: AnalyticsPlanFormularyQuery | None = None
    ) -> AnalyticsListPlanFormularyResponse:
        """The plan's drug formulary summary plus a page of its drugs (tier, then name); ``formulary`` is None and
        ``items`` empty when the plan has no formulary."""
        return self.model(
            AnalyticsListPlanFormularyResponse,
            self.get(f"/analytics/plans/{_id(plan_id)}/formulary", params=_params(query)),
        )

    def list_plan_cost_shares(
        self, plan_id: str, query: AnalyticsPlanCostSharesQuery | None = None
    ) -> AnalyticsListDrugCostSharesResponse:
        """The plan's drug cost sharing, one row per tier and pharmacy channel."""
        return self.model(
            AnalyticsListDrugCostSharesResponse,
            self.get(f"/analytics/plans/{_id(plan_id)}/cost-shares", params=_params(query)),
        )

    # ─── Providers ──────────────────────────────────────────────────────

    def list_providers(self, query: AnalyticsProviderListQuery | None = None) -> AnalyticsListProvidersResponse:
        return self.model(AnalyticsListProvidersResponse, self.get("/analytics/providers", params=_params(query)))

    def get_provider(self, npi: str) -> AnalyticsProviderDetail:
        return self.model(AnalyticsProviderDetail, self.get(f"/analytics/providers/{_id(npi)}"))

    # ─── Networks and states ────────────────────────────────────────────

    def list_networks(self, query: AnalyticsNetworkListQuery | None = None) -> AnalyticsListNetworksResponse:
        return self.model(AnalyticsListNetworksResponse, self.get("/analytics/networks", params=_params(query)))

    def list_states(self, query: AnalyticsStateListQuery | None = None) -> AnalyticsListStatesResponse:
        return self.model(AnalyticsListStatesResponse, self.get("/analytics/states", params=_params(query)))

    # ─── Medical concepts ───────────────────────────────────────────────

    def list_medical_concepts(
        self, query: AnalyticsMedicalConceptListQuery | None = None
    ) -> AnalyticsListMedicalConceptsResponse:
        return self.model(
            AnalyticsListMedicalConceptsResponse, self.get("/analytics/medical-concepts", params=_params(query))
        )

    def list_medical_concept_vocabularies(
        self, query: AnalyticsPageQuery | None = None
    ) -> AnalyticsListVocabulariesResponse:
        return self.model(
            AnalyticsListVocabulariesResponse,
            self.get("/analytics/medical-concepts/vocabularies", params=_params(query)),
        )

    def get_medical_concept(self, concept_id: str) -> AnalyticsMedicalConceptDetail:
        return self.model(AnalyticsMedicalConceptDetail, self.get(f"/analytics/medical-concepts/{_id(concept_id)}"))

    def list_medical_concept_relationships(
        self, concept_id: str, query: AnalyticsConceptRelationshipsQuery | None = None
    ) -> AnalyticsListConceptRelationshipsResponse:
        return self.model(
            AnalyticsListConceptRelationshipsResponse,
            self.get(f"/analytics/medical-concepts/{_id(concept_id)}/relationships", params=_params(query)),
        )

    def list_medical_concept_ancestors(
        self, concept_id: str, query: AnalyticsConceptHierarchyQuery | None = None
    ) -> AnalyticsListConceptHierarchyResponse:
        return self.model(
            AnalyticsListConceptHierarchyResponse,
            self.get(f"/analytics/medical-concepts/{_id(concept_id)}/ancestors", params=_params(query)),
        )

    def list_medical_concept_descendants(
        self, concept_id: str, query: AnalyticsConceptHierarchyQuery | None = None
    ) -> AnalyticsListConceptHierarchyResponse:
        return self.model(
            AnalyticsListConceptHierarchyResponse,
            self.get(f"/analytics/medical-concepts/{_id(concept_id)}/descendants", params=_params(query)),
        )

    # ─── Platform dashboard ─────────────────────────────────────────────
    # Each snapshot is served from the server's cache (core and patients 24 h, health 15 min): ``generated_at`` says
    # how old it is and ``unavailable`` names any section whose store could not be read (left empty; the rest is
    # served). ``AnalyticsDashboardQuery(refresh=True)`` regenerates a snapshot at least 5 minutes old.

    def get_dashboard(self, query: AnalyticsDashboardQuery | None = None) -> AnalyticsPlatformDashboard:
        """Tenants, providers, payer graph, medical concepts, catalog, readiness, attention list and activity."""
        return self.model(AnalyticsPlatformDashboard, self.get("/analytics/dashboard", params=_params(query)))

    def get_dashboard_patients(
        self, query: AnalyticsDashboardQuery | None = None
    ) -> AnalyticsPlatformDashboardPatients:
        """Patients per active tenant, from each tenant's FHIR store metrics; uncounted tenants are in ``skipped``."""
        return self.model(
            AnalyticsPlatformDashboardPatients, self.get("/analytics/dashboard/patients", params=_params(query))
        )

    def get_dashboard_health(self, query: AnalyticsDashboardQuery | None = None) -> AnalyticsPlatformDashboardHealth:
        """Per-API Lambda invocations, errors, throttles, error rate, p95 and status over the last 24 hours."""
        return self.model(
            AnalyticsPlatformDashboardHealth, self.get("/analytics/dashboard/health", params=_params(query))
        )
