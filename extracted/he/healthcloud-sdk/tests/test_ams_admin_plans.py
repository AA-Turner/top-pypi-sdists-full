"""Offline contracts for exact create/configure plan review on the session resource."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudHTTPError


def _plan(**changes):
    return {
        "id": "plan/one",
        "tenant_id": "tenant",
        "user_id": "private-user",
        "session_id": "session/one",
        "agent_id": "agent-one",
        "base_config_version": 7,
        "plan_hash": "a" * 64,
        "model": "synthetic",
        "status": "proposed",
        "plan_json": {"changes": {"instructions": {"before": "before", "after": "after"}}, "file_actions": []},
        "validation_errors": [],
        "review_warnings": [{"message": "private-advisory", "severity": "advisory"}],
        "future_field": "ignored",
    } | changes


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_plans_resource_decodes_both_routes_and_keeps_review_fields():
    """Wrong routes, verbs, bodies, or decoding break this test."""
    from healthcloud.clients.ams_admin_resources import PlansResource, SessionsResource
    from healthcloud.models.ams_tuning import TuningPlan, TuningReviewFinding

    calls: list[tuple[str, str, object, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = request.content or None
        calls.append((request.method, request.url.raw_path.decode().split("?")[0], request.url.query, body))
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/plan"):
            return httpx.Response(201, json=_plan())
        return httpx.Response(200, json=_plan())

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.sessions
        assert isinstance(resource, SessionsResource)
        assert isinstance(resource.plans, PlansResource)
        assert resource.plans._client is client
        assert not hasattr(resource.plans, "close")
        assert callable(resource.plans.apply)
        assert callable(resource.plans.rollback)
        _attach(client, handler)

        generated = resource.plans.generate("session/one", prompt="private prompt", idempotency_key="key")
        assert isinstance(generated, TuningPlan)
        assert generated.id == "plan/one"
        assert generated.agent_id == "agent-one"
        assert generated.base_config_version == 7
        assert generated.review_warnings == [TuningReviewFinding("private-advisory", "advisory")]
        assert generated.plan_json["changes"] == {"instructions": {"before": "before", "after": "after"}}

        created = resource.plans.generate("session/one", operation="create", agent_type="Utility")
        assert created.id == "plan/one"

        reloaded = resource.plans.get("plan/one")
        assert reloaded.id == "plan/one"

        _attach(
            client,
            lambda request: httpx.Response(
                200,
                json=_plan(
                    agent_id=None,
                    base_config_version=None,
                    plan_json={
                        "operation": "create",
                        "summary": "private-summary",
                        "changes": {},
                        "file_actions": [{"operation": "add", "attachment_id": "attachment-one"}],
                        "original_prompt": "private-original-prompt",
                        "agent": {"name": "Proposed"},
                    },
                ),
            ),
        )
        creation = resource.plans.get("plan/one")
        assert creation.agent_id is None
        assert creation.base_config_version is None
        assert creation.plan_json["agent"] == {"name": "Proposed"}

    import json

    assert [(method, path, query, json.loads(body) if body else None) for method, path, query, body in calls] == [
        (
            "POST",
            "/api/ams/vibecoder/sessions/session%2Fone/plan",
            b"",
            {"operation": "modify", "prompt": "private prompt", "idempotency_key": "key"},
        ),
        (
            "POST",
            "/api/ams/vibecoder/sessions/session%2Fone/plan",
            b"",
            {"operation": "create", "agent_type": "Utility"},
        ),
        ("GET", "/api/ams/vibecoder/plans/plan%2Fone", b"", None),
    ]


def test_generate_forwards_an_empty_prompt_so_the_server_owns_the_create_rule():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        import json

        calls.append(json.loads(request.content))
        return httpx.Response(201, json=_plan())

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.sessions.plans.generate("session-one", operation="create", prompt="")
        sdk.ams_admin.sessions.plans.generate("session-one")

    assert calls == [{"operation": "create", "prompt": ""}, {"operation": "modify"}]


def test_plans_refuse_unknown_operations_agent_types_and_path_ids_before_any_request():
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=_plan())

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        plans = sdk.ams_admin.sessions.plans
        with pytest.raises(ValueError, match="operation"):
            plans.generate("session-one", operation="apply")
        with pytest.raises(ValueError, match="agent_type"):
            plans.generate("session-one", agent_type="Utility")
        with pytest.raises(ValueError, match="session_id"):
            plans.generate("  ", prompt="x")
        with pytest.raises(ValueError, match="prompt"):
            plans.generate("session-one", prompt="x" * 20001)
        with pytest.raises(ValueError, match="idempotency_key"):
            plans.generate("session-one", idempotency_key="k" * 129)
        with pytest.raises(ValueError, match="plan_id"):
            plans.get("  ")
        with pytest.raises(ValueError, match="dot segment"):
            plans.get("..")

    assert requests == []


def test_plan_http_errors_are_preserved_for_the_caller():
    for status in (404, 422, 503):
        with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
            _attach(
                sdk.ams_admin,
                lambda request, status=status: httpx.Response(
                    status, json={"detail": "a prompt is required for agent creation"}
                ),
            )
            with pytest.raises(HealthCloudHTTPError) as raised:
                sdk.ams_admin.sessions.plans.generate("session-one", operation="create")
            assert raised.value.status_code == status


def test_apply_sends_the_binding_once_and_decodes_the_applied_plan():
    """Exactly one POST with the reviewed hash, version and confirmation."""
    import json

    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(
            {
                "method": request.method,
                "path": request.url.raw_path.decode().split("?")[0],
                "body": json.loads(request.content),
                "auth": request.headers["Authorization"],
            }
        )
        return httpx.Response(200, json=_plan(status="applied", publication_status="not_applicable"))

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        applied = sdk.ams_admin.sessions.plans.apply(
            "plan/one", plan_hash="a" * 64, expected_config_version=7, confirm=True
        )

    assert calls == [
        {
            "method": "POST",
            "path": "/api/ams/vibecoder/plans/plan%2Fone/apply",
            "body": {"plan_hash": "a" * 64, "expected_config_version": 7, "confirm": True},
            "auth": "Bearer private-token",
        }
    ]
    assert applied.status == "applied"
    # The publication status is a server status code, never a serving claim.
    assert applied.publication_status == "not_applicable"


def test_creation_apply_accepts_the_protocol_filler_version():
    """A creation plan sends 1 because the route schema requires ge=1."""
    import json

    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_plan(agent_id=None, base_config_version=None, status="applied"))

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.sessions.plans.apply("plan-one", plan_hash="a" * 64, expected_config_version=1, confirm=True)

    assert bodies == [{"plan_hash": "a" * 64, "expected_config_version": 1, "confirm": True}]


def test_rollback_always_sends_a_bounded_reason_once():
    import json

    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_plan(status="rolled_back"))

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        plans = sdk.ams_admin.sessions.plans
        plans.rollback("plan-one", expected_config_version=8, confirm=True)
        plans.rollback("plan-one", expected_config_version=8, confirm=True, reason="private-operator-reason")

    # ``reason`` is required by the pinned rollback request schema, so an empty
    # string is a valid wire value and is never omitted.
    assert bodies == [
        {"expected_config_version": 8, "confirm": True, "reason": ""},
        {"expected_config_version": 8, "confirm": True, "reason": "private-operator-reason"},
    ]


def test_apply_and_rollback_refuse_bad_local_input_before_any_request():
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=_plan())

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        plans = sdk.ams_admin.sessions.plans
        with pytest.raises(ValueError, match="plan_hash"):
            plans.apply("plan-one", plan_hash="short", expected_config_version=7, confirm=True)
        # 64 characters is not enough: the hash must be hexadecimal, or the SDK
        # would forward a value every other local bound would refuse.
        with pytest.raises(ValueError, match="plan_hash"):
            plans.apply("plan-one", plan_hash="z" * 64, expected_config_version=7, confirm=True)
        with pytest.raises(ValueError, match="plan_hash"):
            plans.apply("plan-one", plan_hash="a" * 63 + "-", expected_config_version=7, confirm=True)
        with pytest.raises(ValueError, match="expected_config_version"):
            plans.apply("plan-one", plan_hash="a" * 64, expected_config_version=0, confirm=True)
        with pytest.raises(ValueError, match="expected_config_version"):
            plans.apply("plan-one", plan_hash="a" * 64, expected_config_version=True, confirm=True)
        with pytest.raises(ValueError, match="confirm"):
            plans.apply("plan-one", plan_hash="a" * 64, expected_config_version=7, confirm="yes")
        with pytest.raises(ValueError, match="plan_id"):
            plans.apply("  ", plan_hash="a" * 64, expected_config_version=7, confirm=True)
        with pytest.raises(ValueError, match="dot segment"):
            plans.apply("..", plan_hash="a" * 64, expected_config_version=7, confirm=True)
        with pytest.raises(ValueError, match="expected_config_version"):
            plans.rollback("plan-one", expected_config_version=0, confirm=True)
        with pytest.raises(ValueError, match="reason"):
            plans.rollback("plan-one", expected_config_version=7, confirm=True, reason=None)
        with pytest.raises(ValueError, match="reason"):
            plans.rollback("plan-one", expected_config_version=7, confirm=True, reason="x" * 2001)
        with pytest.raises(ValueError, match="plan_id"):
            plans.rollback("", expected_config_version=7, confirm=True)

    assert requests == []


def test_apply_and_rollback_preserve_structured_conflicts_for_the_caller():
    for method, status in (
        ("apply", 409),
        ("apply", 422),
        ("apply", 503),
        ("rollback", 409),
        ("rollback", 503),
    ):
        with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
            _attach(
                sdk.ams_admin,
                lambda request, status=status: httpx.Response(
                    status, json={"detail": {"reason": "concurrent_edit", "message": "private server text"}}
                ),
            )
            plans = sdk.ams_admin.sessions.plans
            with pytest.raises(HealthCloudHTTPError) as raised:
                if method == "apply":
                    plans.apply("plan-one", plan_hash="a" * 64, expected_config_version=7, confirm=True)
                else:
                    plans.rollback("plan-one", expected_config_version=7, confirm=True)
            assert raised.value.status_code == status
            expected = {"status": status}
            if status == 409:
                expected["code"] = "concurrent_edit"
            assert raised.value.parsed_body == expected


@pytest.mark.parametrize("method", ["generate", "get", "apply", "rollback"])
@pytest.mark.parametrize("body", [None, "not-an-object", [], 7, True])
def test_non_object_2xx_plan_bodies_are_refused_as_shape_violations(method, body):
    """#899: a 2xx body that is not the plan object is a validation refusal.

    The shared typed decoder rejects a wrong-shaped response before a caller
    can mistake it for a decoded plan and dereference its fields.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(201 if method == "generate" else 200, json=body)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        plans = sdk.ams_admin.sessions.plans
        with pytest.raises(ValueError) as raised:
            if method == "generate":
                plans.generate("session/one")
            elif method == "get":
                plans.get("plan/one")
            elif method == "apply":
                plans.apply("plan/one", plan_hash="a" * 64, expected_config_version=1, confirm=True)
            else:
                plans.rollback("plan/one", expected_config_version=1, confirm=True)
    expected = "expected a plan object" if body is None else "expected a JSON object for TuningPlan"
    assert str(raised.value) == expected
