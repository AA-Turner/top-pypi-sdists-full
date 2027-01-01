"""AnalyticsClient: URLs, query parameters, typed models and errors, over a mock transport (no network)."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudHTTPError
from healthcloud.models.generated.analytics import (
    AnalyticsConceptHierarchyQuery,
    AnalyticsConceptRelationshipsQuery,
    AnalyticsDashboardQuery,
    AnalyticsMedicalConceptListQuery,
    AnalyticsNetworkListQuery,
    AnalyticsPageQuery,
    AnalyticsPayerListQuery,
    AnalyticsPlanCostSharesQuery,
    AnalyticsPlanFormularyQuery,
    AnalyticsPlanListQuery,
    AnalyticsProviderListQuery,
    AnalyticsStateListQuery,
)

PAGE = {"items": [], "total": 0, "limit": 25, "offset": 0}
SNAPSHOT = {
    "generated_at": "2026-12-09T21:38:48Z",
    "expires_at": "2026-12-10T21:38:48Z",
    "cached": True,
    "environment": "dev",
    "unavailable": [],
}


def make(response: httpx.Response | dict | None = None):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if isinstance(response, httpx.Response):
            return response
        return httpx.Response(200, json=PAGE if response is None else response)

    sdk = HCSDK(environment="dev", access_token="tok")
    client = sdk.analytics
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return sdk, client, calls


def test_targets_the_analytics_host_with_the_bearer_token():
    sdk, client, calls = make()
    with sdk:
        client.list_states()
    assert str(calls[0].url) == "https://dev-api-analytics.health.cloud/analytics/states"
    assert calls[0].headers["Authorization"] == "Bearer tok"


def test_has_no_connect():
    sdk, client, _ = make()
    with sdk:
        assert not hasattr(client, "connect")


def test_the_paging_envelope_is_typed():
    body = {
        "items": [{"payer_id": "PY-A", "name": "A", "segments": [], "states": ["HI"], "plans": 2, "networks": 1}],
        "total": 40,
        "limit": 1,
        "offset": 10,
    }
    sdk, client, calls = make(body)
    with sdk:
        page = client.list_payers(AnalyticsPayerListQuery(limit=1, offset=10))
    assert (page.total, page.limit, page.offset) == (40, 1, 10)
    assert page.items[0].payer_id == "PY-A" and page.items[0].states == ["HI"]
    assert dict(calls[0].url.params) == {"limit": "1", "offset": "10"}


@pytest.mark.parametrize(
    "method,query,path,params",
    [
        (
            "list_payers",
            AnalyticsPayerListQuery(q="hm", state="HI", type="medicaid"),
            "/analytics/payers",
            {"q": "hm", "state": "HI", "type": "medicaid"},
        ),
        (
            "list_plans",
            AnalyticsPlanListQuery(payer="PY-A", plan_year="2026", metal_tier="gold", network="HI:n1"),
            "/analytics/plans",
            {"payer": "PY-A", "plan_year": "2026", "metal_tier": "gold", "network": "HI:n1"},
        ),
        (
            "list_providers",
            AnalyticsProviderListQuery(q="smith", specialty="207N00000X", state="HI"),
            "/analytics/providers",
            {"q": "smith", "specialty": "207N00000X", "state": "HI"},
        ),
        (
            "list_networks",
            AnalyticsNetworkListQuery(payer="PY-A", kind="ppo"),
            "/analytics/networks",
            {"payer": "PY-A", "kind": "ppo"},
        ),
        ("list_states", AnalyticsStateListQuery(q="a"), "/analytics/states", {"q": "a"}),
        (
            "list_medical_concepts",
            AnalyticsMedicalConceptListQuery(q="asthma", vocabulary="SNOMED", active=True),
            "/analytics/medical-concepts",
            {"q": "asthma", "vocabulary": "SNOMED", "active": "true"},
        ),
        (
            "list_medical_concept_vocabularies",
            AnalyticsPageQuery(limit=2),
            "/analytics/medical-concepts/vocabularies",
            {"limit": "2"},
        ),
    ],
)
def test_list_filters_are_query_parameters(method, query, path, params):
    sdk, client, calls = make()
    with sdk:
        getattr(client, method)(query)
    assert calls[0].url.path == path
    assert dict(calls[0].url.params) == params


@pytest.mark.parametrize(
    "method,query,raw_path,params",
    [
        (
            "list_plan_formulary",
            AnalyticsPlanFormularyQuery(
                q="metformin", tier="3", prior_authorization=True, step_therapy=False, limit=10
            ),
            "/analytics/plans/HI%3A2026%3Ap1/formulary",
            {"q": "metformin", "tier": "3", "prior_authorization": "true", "step_therapy": "false", "limit": "10"},
        ),
        (
            "list_plan_cost_shares",
            AnalyticsPlanCostSharesQuery(tier="specialty", source="issuer_plan_file"),
            "/analytics/plans/HI%3A2026%3Ap1/cost-shares",
            {"tier": "specialty", "source": "issuer_plan_file"},
        ),
    ],
)
def test_plan_formulary_and_cost_share_routes(method, query, raw_path, params):
    sdk, client, calls = make()
    with sdk:
        getattr(client, method)("HI:2026:p1", query)
    assert calls[0].url.raw_path.decode().split("?")[0] == raw_path
    assert dict(calls[0].url.params) == params


def test_the_plan_formulary_and_cost_share_models():
    body = {
        "formulary": {
            "id": "HI:2026:00026001",
            "has_drug_list": True,
            "drug_count": 2,
            "drugs_by_tier": {"1": 2},
            "mapping_issues": ["x"],
            "plan_count": 1,
        },
        "items": [
            {"rxcui": "197361", "name": "amlodipine", "concept_id": "RXNORM:197361", "tier": 1, "step_therapy": True}
        ],
        "total": 2,
        "limit": 1,
        "offset": 0,
    }
    sdk, client, _ = make(body)
    with sdk:
        page = client.list_plan_formulary("HI:2026:p1")
    assert page.formulary.drugs_by_tier == {"1": 2} and page.formulary.mapping_issues == ["x"]
    assert page.items[0].concept_id == "RXNORM:197361" and page.items[0].step_therapy is True
    assert page.items[0].prior_authorization is False and page.total == 2

    sdk, client, _ = make({"items": [{"source": "issuer_plan_file", "tier": 3, "copay_usd": 5.0}], "total": 1})
    with sdk:
        costs = client.list_plan_cost_shares("HI:2026:p1")
    assert costs.items[0].copay_usd == 5.0 and costs.items[0].mail_order is None


def test_unset_filters_are_omitted():
    sdk, client, calls = make()
    with sdk:
        client.list_plans()
        client.list_plans(AnalyticsPlanListQuery(state="HI"))
    assert dict(calls[0].url.params) == {} and dict(calls[1].url.params) == {"state": "HI"}


@pytest.mark.parametrize(
    "call,raw_path",
    [
        (lambda c: c.get_payer("PY-HMSA"), "/analytics/payers/PY-HMSA"),
        (
            lambda c: c.list_payer_plans("PY-HMSA", AnalyticsPlanListQuery(state="HI")),
            "/analytics/payers/PY-HMSA/plans",
        ),
        (lambda c: c.list_payer_networks("PY-HMSA"), "/analytics/payers/PY-HMSA/networks"),
        (lambda c: c.list_payer_providers("PY-HMSA"), "/analytics/payers/PY-HMSA/providers"),
        (lambda c: c.get_plan("HI:2026:18350HI0880001"), "/analytics/plans/HI%3A2026%3A18350HI0880001"),
        (lambda c: c.get_provider("1234567890"), "/analytics/providers/1234567890"),
        (lambda c: c.get_medical_concept("SNOMED:195967001"), "/analytics/medical-concepts/SNOMED%3A195967001"),
        (
            lambda c: c.list_medical_concept_relationships(
                "SNOMED:1", AnalyticsConceptRelationshipsQuery(direction="both")
            ),
            "/analytics/medical-concepts/SNOMED%3A1/relationships",
        ),
        (
            lambda c: c.list_medical_concept_ancestors("SNOMED:1", AnalyticsConceptHierarchyQuery(max_depth=3)),
            "/analytics/medical-concepts/SNOMED%3A1/ancestors",
        ),
        (
            lambda c: c.list_medical_concept_descendants("SNOMED:1"),
            "/analytics/medical-concepts/SNOMED%3A1/descendants",
        ),
    ],
)
def test_ids_are_percent_encoded_path_segments(call, raw_path):
    sdk, client, calls = make({})
    with sdk:
        call(client)
    assert calls[0].url.raw_path.decode().split("?")[0] == raw_path


def test_an_empty_id_is_refused_before_any_request():
    sdk, client, calls = make()
    with sdk, pytest.raises(ValueError):
        client.get_payer("")
    assert calls == []


def test_plan_detail_and_provider_detail_models():
    sdk, client, _ = make(
        {
            "id": "HI:2026:p1",
            "plan_id": "p1",
            "name": "Plat",
            "properties": {"deductible_individual": 500},
            "payer": {"payer_id": "PY-A", "name": "A"},
            "networks": [{"id": "HI:n1", "network_id": "n1", "providers": 4}],
            "formulary": None,
        }
    )
    with sdk:
        plan = client.get_plan("HI:2026:p1")
    assert plan.properties == {"deductible_individual": 500}
    assert plan.payer.payer_id == "PY-A" and plan.networks[0].providers == 4 and plan.formulary is None


@pytest.mark.parametrize("status", [401, 404])
def test_error_statuses_raise_http_errors(status):
    sdk, client, _ = make(httpx.Response(status, json={"error": "nope"}))
    with sdk, pytest.raises(HealthCloudHTTPError) as error:
        client.get_payer("PY-A")
    assert error.value.status_code == status


@pytest.mark.parametrize(
    "method,path",
    [
        ("get_dashboard", "/analytics/dashboard"),
        ("get_dashboard_patients", "/analytics/dashboard/patients"),
        ("get_dashboard_health", "/analytics/dashboard/health"),
    ],
)
def test_dashboard_snapshots_are_served_cached_or_refreshed(method, path):
    sdk, client, calls = make(SNAPSHOT)
    with sdk:
        getattr(client, method)()
        getattr(client, method)(AnalyticsDashboardQuery(refresh=True))
    assert [c.url.path for c in calls] == [path, path]
    assert [c.method for c in calls] == ["GET", "GET"]
    assert dict(calls[0].url.params) == {}
    assert dict(calls[1].url.params) == {"refresh": "true"}


def test_the_dashboard_models():
    core = {
        **SNAPSHOT,
        "unavailable": ["activity"],
        "kpis": [{"key": "tenants_active", "label": "Active tenants", "value": 53, "previous": None, "source": "x"}],
        "tenants": {"total": 870, "pending": 806, "by_storage": [{"key": "google_fhir", "count": 870}]},
        "directory": {"payers": 124, "vocabularies": [{"vocabulary": "SNOMED", "concept_count": 380000}]},
        "top_payers": [{"payer_id": "PY-A", "name": "A", "plans": 2, "networks": 1, "has_providers": True}],
        "activity": [],
    }
    sdk, client, _ = make(core)
    with sdk:
        snap = client.get_dashboard()
    assert snap.cached is True and snap.unavailable == ["activity"]
    assert snap.tenants.pending == 806 and snap.tenants.by_storage[0].key == "google_fhir"
    assert snap.directory.vocabularies[0].concept_count == 380000 and snap.kpis[0].previous is None
    assert snap.top_payers[0].has_providers is True and snap.top_payers[0].has_formulary is False

    patients = {
        **SNAPSHOT,
        "total": 4687,
        "previous_total": None,
        "previous_comparison": "no_history",
        "tenants_active": 53,
        "tenants_counted": 34,
        "by_tenant": [{"tenant_id": "amsci", "name": "AMS", "patients": 2988}],
        "skipped": [{"tenant_id": "wombs", "reason": "no_store"}],
    }
    sdk, client, _ = make(patients)
    with sdk:
        counted = client.get_dashboard_patients()
    assert counted.by_tenant[0].patients == 2988 and counted.skipped[0].reason == "no_store"
    assert counted.previous_total is None and counted.tenants_counted == 34

    health = {
        **SNAPSHOT,
        "window_hours": 24,
        "services": [
            {
                "service": "graph",
                "function": "hcs-graph-dev",
                "invocations": None,
                "errors": None,
                "throttles": None,
                "error_rate": None,
                "p95_ms": None,
                "status": "unavailable",
            },
            {
                "service": "patient",
                "function": "hcs-patient-dev",
                "invocations": 100,
                "errors": 5,
                "throttles": 0,
                "error_rate": 0.05,
                "p95_ms": 300.0,
                "status": "failing",
            },
        ],
    }
    sdk, client, _ = make(health)
    with sdk:
        services = client.get_dashboard_health().services
    assert services[0].status == "unavailable" and services[0].invocations is None
    assert services[1].error_rate == 0.05 and services[1].function == "hcs-patient-dev"


def test_a_non_platform_caller_gets_an_http_error_on_the_dashboard():
    sdk, client, _ = make(httpx.Response(401, json={"error": "Platform admin authentication required"}))
    with sdk, pytest.raises(HealthCloudHTTPError) as exc:
        client.get_dashboard()
    assert exc.value.status_code == 401
