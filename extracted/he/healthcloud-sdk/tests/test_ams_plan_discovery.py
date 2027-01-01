"""Owned session plan discovery uses GET metadata, never generation replay."""

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.models.ams_tuning import TuningPlanPage, TuningPlanSummary


def page():
    return {
        "tenant_id": "tenant",
        "session_id": "session/one",
        "next_before_plan_id": "plan-one",
        "plans": [
            {
                "id": "plan-one",
                "tenant_id": "tenant",
                "session_id": "session/one",
                "agent_id": "agent",
                "operation": "modify",
                "base_config_version": 1,
                "plan_hash": "a" * 64,
                "status": "proposed",
                "created_at": "2026-01-01T00:00:00Z",
                "updated_at": "2026-01-01T00:00:00Z",
                "plan_json": {"instructions": "private-content"},
            }
        ],
    }


def test_discovery_get_encodes_session_and_forwards_exact_filters():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=page())

    with HCSDK(access_token="synthetic", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        sdk.ams_admin._client.close()
        sdk.ams_admin._client = httpx.Client(transport=httpx.MockTransport(handler))
        result = sdk.ams_admin.sessions.plans.list(
            "session/one", limit=2, before_plan_id="plan/older", idempotency_key=" key "
        )
    assert isinstance(result, TuningPlanPage)
    assert isinstance(result.plans[0], TuningPlanSummary)
    assert result.plans[0].id == result.next_before_plan_id == "plan-one"
    assert "private-content" not in str(result.to_dict())
    assert len(calls) == 1 and calls[0].method == "GET"
    assert calls[0].url.raw_path.split(b"?")[0] == b"/api/ams/vibecoder/sessions/session%2Fone/plans"
    assert dict(calls[0].url.params) == {"limit": "2", "before_plan_id": "plan/older", "idempotency_key": " key "}
    assert not calls[0].content


@pytest.mark.parametrize(
    "options",
    [
        {"limit": 0},
        {"limit": 101},
        {"limit": True},
        {"before_plan_id": ""},
        {"before_plan_id": "x" * 129},
        {"idempotency_key": " "},
        {"idempotency_key": "x" * 129},
    ],
)
def test_invalid_discovery_bounds_never_send_a_request(options):
    with HCSDK(access_token="synthetic", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        sdk.ams_admin._client.close()
        sdk.ams_admin._client = httpx.Client(
            transport=httpx.MockTransport(lambda request: pytest.fail("invalid input sent"))
        )
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.plans.list("session-one", **options)


@pytest.mark.parametrize(
    "body", [{}, {"plans": None}, {"tenant_id": "tenant", "session_id": "session", "plans": [None]}]
)
def test_invalid_discovery_response_is_refused(body):
    with HCSDK(access_token="synthetic", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        sdk.ams_admin._client.close()
        sdk.ams_admin._client = httpx.Client(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json=body))
        )
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.plans.list("session-one")
