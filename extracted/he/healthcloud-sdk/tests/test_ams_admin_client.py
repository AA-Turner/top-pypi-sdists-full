"""Offline contracts against the AMS agents and VibeCoder routes."""

import json

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import EmptyConfigurationExportError, HealthCloudHTTPError, HealthCloudNetworkError

HASH = "a" * 64
AGENT = {
    "id": "agent/one",
    "tenant_id": "tenant",
    "created_by_user_id": "user",
    "name": "CareCo",
    "type": "Application",
    "key": "careco",
    "config_version": 7,
    "instructions": "Synthetic instructions",
    "greetings": {"en-US": "Hello", "pt-BR": "Olá"},
    "tool_ids": ["tool"],
    "skill_ids": ["skill"],
    "guardrail_ids": ["guardrail"],
    "opening_suggestions_options": {"en-US": [{"id": "chip", "label": "Hello"}]},
}
SESSION = {"id": "session/one", "tenant_id": "tenant", "user_id": "user", "agent_id": "agent/one", "mode": "plan"}
PLAN = {
    "id": "plan/one",
    "tenant_id": "tenant",
    "user_id": "user",
    "agent_id": "agent/one",
    "session_id": "session/one",
    "base_config_version": 7,
    "plan_hash": HASH,
    "status": "proposed",
    "model": "synthetic-model",
    "created_at": "2026-10-20T00:00:00Z",
    "updated_at": "2026-10-20T00:00:00Z",
    "validation_errors": [],
    "review_warnings": [{"message": "Review required", "severity": "advisory"}],
    "plan_json": {
        "operation": "modify",
        "changes": {"instructions": None, "greetings": {"en-US": "Hello"}},
        "VendorKey": {"mixedCase": None},
        "items": [{"Keep-Key": None}],
    },
}


def attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_tuning_wire_contract():
    # Wrong routes/body/auth or recursive key normalization must fail this test.
    from healthcloud.clients.ams_admin import AmsAdminClient
    from healthcloud.models.ams_tuning import AgentConfig, TuningPlan, TuningSession

    expected = iter(
        [
            ("GET", "/agents/agent%2Fone", None, AGENT),
            ("POST", "/vibecoder/sessions", {"agent_id": "agent/one", "mode": "plan"}, SESSION),
            (
                "POST",
                "/vibecoder/sessions/session%2Fone/plan",
                {"operation": "modify", "prompt": "Tune", "idempotency_key": "once"},
                PLAN,
            ),
            ("GET", "/vibecoder/plans/plan%2Fone", None, PLAN),
            (
                "POST",
                "/vibecoder/plans/plan%2Fone/apply",
                {"plan_hash": HASH, "expected_config_version": 7, "confirm": True},
                PLAN | {"status": "applied"},
            ),
            (
                "POST",
                "/vibecoder/plans/plan%2Fone/rollback",
                {"expected_config_version": 8, "confirm": True, "reason": "Synthetic revert"},
                PLAN | {"status": "rolled_back"},
            ),
        ]
    )
    calls = []

    def handler(request):
        method, path, body, response = next(expected)
        assert request.method == method
        assert str(request.url) == "https://ams.example.test/api/ams" + path
        assert request.headers["Authorization"] == "Bearer private-token"
        assert (json.loads(request.content) if request.content else None) == body
        calls.append(path)
        return httpx.Response(200, json=response)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        attach(client, handler)
        agent = client.get_agent("agent/one")
        assert isinstance(agent, AgentConfig)
        assert agent.instructions == "Synthetic instructions"
        assert agent.greetings == {"en-US": "Hello", "pt-BR": "Olá"}
        assert agent.opening_suggestions_options == {"en-US": [{"id": "chip", "label": "Hello"}]}
        assert (agent.key, agent.config_version, agent.tool_ids, agent.skill_ids, agent.guardrail_ids) == (
            "careco",
            7,
            ["tool"],
            ["skill"],
            ["guardrail"],
        )
        session = client.create_tuning_session("agent/one")
        assert isinstance(session, TuningSession)
        assert (session.id, session.tenant_id, session.user_id, session.agent_id) == (
            "session/one",
            "tenant",
            "user",
            "agent/one",
        )
        plan = client.generate_tuning_plan("session/one", prompt="Tune", idempotency_key="once")
        assert isinstance(plan, TuningPlan)
        assert plan.plan_json == PLAN["plan_json"]
        assert plan.to_dict()["plan_json"] == PLAN["plan_json"]
        assert plan.review_warnings[0].severity == "advisory"
        assert (
            plan.id,
            plan.tenant_id,
            plan.user_id,
            plan.agent_id,
            plan.session_id,
            plan.base_config_version,
            plan.plan_hash,
            plan.validation_errors,
        ) == ("plan/one", "tenant", "user", "agent/one", "session/one", 7, HASH, [])
        assert client.get_tuning_plan("plan/one").plan_json == PLAN["plan_json"]
        assert (
            client.apply_tuning_plan("plan/one", plan_hash=HASH, expected_config_version=7, confirm=True).status
            == "applied"
        )
        assert (
            client.rollback_tuning_plan(
                "plan/one", expected_config_version=8, confirm=True, reason="Synthetic revert"
            ).status
            == "rolled_back"
        )
    assert len(calls) == 6


def test_generate_tuning_plan_sends_exact_changes_only_when_given():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=PLAN)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        attach(client, handler)
        client.generate_tuning_plan(
            "session/one", prompt="Tune", idempotency_key="once", exact_changes={"instructions": "x" * 20000}
        )
        client.generate_tuning_plan("session/one", prompt="Tune", idempotency_key="twice")
        for bad in ({}, ["instructions"]):
            with pytest.raises(ValueError):
                client.generate_tuning_plan("session/one", prompt="Tune", idempotency_key="no", exact_changes=bad)
    assert bodies == [
        {
            "operation": "modify",
            "prompt": "Tune",
            "idempotency_key": "once",
            "exact_changes": {"instructions": "x" * 20000},
        },
        {"operation": "modify", "prompt": "Tune", "idempotency_key": "twice"},
    ]


def test_conflict_timeout_and_publish_failure_are_preserved():
    with HCSDK(access_token="private-token") as sdk:
        client = sdk.ams_admin
        calls = []
        conflict = {"detail": {"reason": "concurrent_edit", "message": "Reload"}}

        def handler(request):
            calls.append(request)
            if len(calls) == 1:
                return httpx.Response(409, json=conflict)
            if len(calls) == 2:
                raise httpx.ReadTimeout("unknown outcome", request=request)
            return httpx.Response(200, json=PLAN | {"status": "publish_failed"})

        attach(client, handler)
        with pytest.raises(HealthCloudHTTPError) as error:
            client.apply_tuning_plan("plan", plan_hash=HASH, expected_config_version=7, confirm=True)
        assert error.value.status_code == 409
        assert error.value.parsed_body == {"status": 409, "code": "concurrent_edit"}
        with pytest.raises(HealthCloudNetworkError) as error:
            client.apply_tuning_plan("plan", plan_hash=HASH, expected_config_version=7, confirm=True)
        assert isinstance(error.value.cause, httpx.ReadTimeout)
        assert len(calls) == 2
        assert (
            client.apply_tuning_plan("plan", plan_hash=HASH, expected_config_version=7, confirm=True).status
            == "publish_failed"
        )
        assert len(calls) == 3


@pytest.mark.parametrize("identifier", [".", ".."])
@pytest.mark.parametrize(
    "method,arguments",
    [
        ("get_agent", {}),
        ("create_tuning_session", {}),
        ("generate_tuning_plan", {"prompt": "Tune", "idempotency_key": "once"}),
        ("get_tuning_plan", {}),
        ("apply_tuning_plan", {"plan_hash": HASH, "expected_config_version": 1, "confirm": True}),
        ("rollback_tuning_plan", {"expected_config_version": 1, "confirm": True, "reason": "Revert"}),
    ],
)
def test_dot_segment_ids_send_no_request(identifier, method, arguments):
    with HCSDK() as sdk:
        attach(sdk.ams_admin, lambda request: pytest.fail("Dot-segment ID reached transport"))
        with pytest.raises(ValueError, match="must not be a dot segment"):
            getattr(sdk.ams_admin, method)(identifier, **arguments)


@pytest.mark.parametrize("identifier", ["agent.one", "agent..one", "..."])
def test_ids_containing_dots_keep_the_agent_route(identifier):
    calls = []

    def handler(request):
        calls.append(str(request.url))
        return httpx.Response(200, json=AGENT | {"id": identifier})

    with HCSDK() as sdk:
        attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.get_agent(identifier).id == identifier
    assert calls == [f"https://dev-ams-services.health.cloud/api/ams/agents/{identifier}"]


@pytest.mark.parametrize(
    "plan_hash",
    ["g" * 64, "a" * 63 + "!", " " * 64, "a" * 63 + "\n", b"a" * 64, None, 64],
    ids=["nonhex", "punctuation", "whitespace", "newline", "bytes", "null", "integer"],
)
def test_legacy_apply_refuses_invalid_plan_hash_before_transport(plan_hash):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=PLAN)

    with HCSDK() as sdk:
        attach(sdk.ams_admin, handler)
        with pytest.raises(ValueError, match="plan_hash"):
            sdk.ams_admin.apply_tuning_plan("plan", plan_hash=plan_hash, expected_config_version=7, confirm=True)
    assert calls == []


@pytest.mark.parametrize("plan_hash", ["a" * 64, "A" * 64, "0123456789aBcDeF" * 4])
def test_legacy_apply_preserves_valid_hex_hash_on_a_single_post(plan_hash):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=PLAN | {"plan_hash": plan_hash, "status": "applied"})

    with HCSDK() as sdk:
        attach(sdk.ams_admin, handler)
        result = sdk.ams_admin.apply_tuning_plan(
            "plan/one", plan_hash=plan_hash, expected_config_version=7, confirm=True
        )
    assert result.plan_hash == plan_hash
    assert len(calls) == 1 and calls[0].method == "POST"
    assert calls[0].url.raw_path == b"/api/ams/vibecoder/plans/plan%2Fone/apply"
    assert json.loads(calls[0].content) == {"plan_hash": plan_hash, "expected_config_version": 7, "confirm": True}


def test_invalid_inputs_send_no_request():
    with HCSDK() as sdk:
        client = sdk.ams_admin

        def handler(request):
            pytest.fail(f"Invalid input reached transport: {request.method} {request.url}")

        attach(client, handler)
        invalid_calls = [
            lambda: client.get_agent(""),
            lambda: client.create_tuning_session(""),
            lambda: client.generate_tuning_plan("", prompt="Tune", idempotency_key="once"),
            lambda: client.get_tuning_plan(""),
            lambda: client.apply_tuning_plan("", plan_hash=HASH, expected_config_version=1, confirm=True),
            lambda: client.rollback_tuning_plan("", expected_config_version=1, confirm=True, reason=""),
        ]
        invalid_calls += [
            lambda h=h: client.apply_tuning_plan("plan", plan_hash=h, expected_config_version=1, confirm=True)
            for h in ("", "a" * 63, "a" * 65)
        ]
        invalid_calls += [
            lambda v=v: client.apply_tuning_plan("plan", plan_hash=HASH, expected_config_version=v, confirm=True)
            for v in (0, -1)
        ]
        invalid_calls += [
            lambda v=v: client.rollback_tuning_plan("plan", expected_config_version=v, confirm=True, reason="")
            for v in (0, -1)
        ]
        for call in invalid_calls:
            with pytest.raises(ValueError):
                call()


@pytest.mark.parametrize(
    "method,arguments",
    [
        ("generate_tuning_plan", {"prompt": "Tune"}),
        ("generate_tuning_plan", {"idempotency_key": "once"}),
        ("apply_tuning_plan", {"expected_config_version": 1, "confirm": True}),
        ("apply_tuning_plan", {"plan_hash": HASH, "confirm": True}),
        ("apply_tuning_plan", {"plan_hash": HASH, "expected_config_version": 1}),
        ("rollback_tuning_plan", {"expected_config_version": 1, "confirm": True}),
        ("rollback_tuning_plan", {"expected_config_version": 1, "reason": "Revert"}),
        ("rollback_tuning_plan", {"confirm": True, "reason": "Revert"}),
    ],
)
def test_required_request_arguments_cannot_be_omitted(method, arguments):
    with HCSDK() as sdk:
        attach(sdk.ams_admin, lambda request: pytest.fail("Incomplete request sent"))
        with pytest.raises(TypeError):
            getattr(sdk.ams_admin, method)("id", **arguments)


def test_confirmation_is_never_inferred():
    with HCSDK() as sdk:
        calls = []

        def handler(request):
            assert json.loads(request.content)["confirm"] is False
            calls.append(request)
            return httpx.Response(400, json={"detail": "confirm=true is required"})

        attach(sdk.ams_admin, handler)
        with pytest.raises(HealthCloudHTTPError) as error:
            sdk.ams_admin.apply_tuning_plan("plan", plan_hash=HASH, expected_config_version=1, confirm=False)
        assert error.value.status_code == 400
        with pytest.raises(HealthCloudHTTPError):
            sdk.ams_admin.rollback_tuning_plan("plan", expected_config_version=1, confirm=False, reason="")
        assert len(calls) == 2


@pytest.mark.parametrize(
    "revision_fields,expected",
    [({}, None), ({"config_version": None}, None), ({"config_version": 1}, 1), ({"config_version": 7}, 7)],
    ids=["omitted", "null", "initial-server-version", "updated-server-version"],
)
def test_agent_revision_is_never_inferred(revision_fields, expected):
    response = {key: value for key, value in AGENT.items() if key != "config_version"}
    response.update(revision_fields)
    with HCSDK() as sdk:
        attach(sdk.ams_admin, lambda request: httpx.Response(200, json=response))
        agent = sdk.ams_admin.get_agent("agent/one")
    assert agent.config_version == expected
    if expected is None:
        assert agent.config_version is None
        assert "config_version" not in agent.to_dict()
    else:
        assert agent.to_dict()["config_version"] == expected


def test_list_agents_wire_contract():
    from healthcloud.models.ams_tuning import AgentConfig

    file_runtime = {"adapter": "file", "runtime": "pydantic_ai", "definition_key": "careco", "enabled": True}
    opaque_runtime = {"adapter": {"private": "backend text"}, "runtime": ["unexpected"]}
    agents = [
        AGENT | {"runtime_configuration": file_runtime},
        AGENT | {"id": "two", "runtime_configuration": opaque_runtime},
        AGENT | {"id": "three"},
    ]
    calls = []

    def handler(request):
        calls.append((request.method, str(request.url), request.headers.get("Authorization"), request.content))
        return httpx.Response(200, json=agents)

    with HCSDK(access_token="private-token") as sdk:
        attach(sdk.ams_admin, handler)
        result = sdk.ams_admin.list_agents()
    assert calls == [("GET", "https://dev-ams-services.health.cloud/api/ams/agents", "Bearer private-token", b"")]
    assert all(isinstance(agent, AgentConfig) for agent in result)
    assert [agent.runtime_configuration for agent in result] == [file_runtime, opaque_runtime, None]


@pytest.mark.parametrize("body", [{"agents": []}, [AGENT, "not-an-agent"], "text", None])
def test_list_agents_rejects_non_list(body):
    with HCSDK() as sdk:
        attach(sdk.ams_admin, lambda request: httpx.Response(200, json=body))
        with pytest.raises(ValueError, match="expected a list of agent objects"):
            sdk.ams_admin.list_agents()


@pytest.mark.parametrize(
    "export_format,body",
    [
        ("json", '{"schema_version": 1, "z": 1, "a": 12345678901234567890123, "f": 1.10}\n'),
        ("yaml", "schema_version: 1\nz: 1\na: 12345678901234567890123\r\n"),
    ],
)
def test_export_returns_server_text_unparsed(export_format, body):
    calls = []

    def handler(request):
        calls.append((request.method, str(request.url)))
        return httpx.Response(200, text=body, headers={"content-type": "application/json"})

    with HCSDK(access_token="private-token") as sdk:
        attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.export_agent_configuration("agent/one", format=export_format) == body
    assert calls == [
        (
            "GET",
            f"https://dev-ams-services.health.cloud/api/ams/agents/agent%2Fone/configuration/export?format={export_format}",
        )
    ]


def test_export_preserves_non_ascii_utf8_bytes_regardless_of_declared_charset():
    body = "name: Agent caf\u00e9 \u2713\n".encode()
    with HCSDK() as sdk:
        attach(
            sdk.ams_admin,
            lambda request: httpx.Response(200, content=body, headers={"content-type": "text/yaml; charset=latin-1"}),
        )
        assert sdk.ams_admin.export_agent_configuration("agent", format="yaml").encode("utf-8") == body


@pytest.mark.parametrize(
    "content,content_type",
    [
        (b"name: Agent caf\xe9\n", "text/yaml; charset=latin-1"),
        (b'{"name": "\xff\xfe"}\n', "application/json"),
    ],
)
def test_export_refuses_non_utf8_body_instead_of_altering_it(content, content_type):
    with HCSDK() as sdk:
        attach(
            sdk.ams_admin, lambda request: httpx.Response(200, content=content, headers={"content-type": content_type})
        )
        with pytest.raises(ValueError, match="not valid UTF-8") as error:
            sdk.ams_admin.export_agent_configuration("agent", format="yaml")
    assert "Agent" not in str(error.value)


def test_export_rejects_bad_format_empty_body_and_redirect():
    with HCSDK() as sdk:
        attach(sdk.ams_admin, lambda request: pytest.fail("Invalid format reached transport"))
        with pytest.raises(ValueError, match="format"):
            sdk.ams_admin.export_agent_configuration("agent", format="toml")
        with pytest.raises(ValueError):
            sdk.ams_admin.export_agent_configuration("", format="json")

        attach(sdk.ams_admin, lambda request: httpx.Response(200, text="  \n"))
        with pytest.raises(ValueError, match="empty configuration export") as empty:
            sdk.ams_admin.export_agent_configuration("agent", format="json")
        assert isinstance(empty.value, EmptyConfigurationExportError)

        attach(
            sdk.ams_admin,
            lambda request: httpx.Response(302, text="<html>login</html>", headers={"location": "https://login.test"}),
        )
        with pytest.raises(HealthCloudHTTPError) as error:
            sdk.ams_admin.export_agent_configuration("agent", format="yaml")
    assert error.value.status_code == 302


def test_set_agent_lifecycle_wire_contract_is_one_bounded_put():
    # The lifecycle body is exactly status+active: AIAgentUpdate accepts ~40
    # fields, so any extra key here would be a generic CRUD fallback.
    from healthcloud.clients.ams_admin import AmsAdminClient

    calls = []

    def handler(request):
        assert request.method == "PUT"
        assert str(request.url) == "https://ams.example.test/api/ams/agents/agent%2Fone"
        assert request.headers["Authorization"] == "Bearer private-token"
        assert json.loads(request.content) == {"status": "disabled", "active": False}
        calls.append(request)
        return httpx.Response(200, json=AGENT | {"status": "disabled", "active": False, "config_version": 8})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        attach(client, handler)
        agent = client.set_agent_lifecycle("agent/one", status="disabled", active=False)

    assert len(calls) == 1
    assert (agent.id, agent.status, agent.active, agent.config_version) == ("agent/one", "disabled", False, 8)


def test_set_agent_lifecycle_rejects_unsupported_input_before_any_request():
    from healthcloud.clients.ams_admin import AmsAdminClient

    def handler(request):  # pragma: no cover - no request may be sent
        raise AssertionError(f"unexpected request {request.method} {request.url}")

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        attach(client, handler)
        for status in ("archived", "draft", "ACTIVE"):
            with pytest.raises(ValueError, match="status must be"):
                client.set_agent_lifecycle("agent/one", status=status, active=False)
        with pytest.raises(ValueError, match="active must be a boolean"):
            client.set_agent_lifecycle("agent/one", status="disabled", active=0)
        for agent_id in ("", "  ", ".", ".."):
            with pytest.raises(ValueError, match="agent_id"):
                client.set_agent_lifecycle(agent_id, status="disabled", active=False)


def test_set_agent_assignments_wire_contract_carries_only_the_given_fields():
    # The body must be exactly the reference fields the caller passed: omitted
    # fields stay untouched, None clears a nullable scalar, a list replaces the
    # family, and ids are de-duplicated with order preserved.
    from healthcloud.clients.ams_admin import AmsAdminClient

    calls = []

    def handler(request):
        assert request.method == "PUT"
        assert str(request.url) == "https://ams.example.test/api/ams/agents/agent%2Fone"
        assert json.loads(request.content) == {
            "team_id": None,
            "skill_ids": ["skill-a", "skill-b"],
            "tool_ids": [],
            "policy_ids": ["policy-a"],
        }
        calls.append(request)
        return httpx.Response(200, json=AGENT | {"tool_ids": []})

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        attach(client, handler)
        agent = client.set_agent_assignments(
            "agent/one",
            team_id=None,
            skill_ids=["skill-a", "skill-b", "skill-a"],
            tool_ids=[],
            policy_ids=["policy-a"],
        )

    assert len(calls) == 1
    assert agent.id == "agent/one"


def test_set_agent_assignments_rejects_unsupported_input_before_any_request():
    from healthcloud.clients.ams_admin import AmsAdminClient

    def handler(request):  # pragma: no cover - no request may be sent
        raise AssertionError(f"unexpected request {request.method} {request.url}")

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        attach(client, handler)
        # An empty body would be a meaningless PUT.
        with pytest.raises(ValueError, match="at least one assignment field"):
            client.set_agent_assignments("agent/one")
        # Families must be lists of ids, never a bare string or a dict.
        for value in ("tool", {"tool": True}, 3, [""]):
            with pytest.raises(ValueError, match="tool_ids"):
                client.set_agent_assignments("agent/one", tool_ids=value)
        for value in ([""], [".", ".."], [None]):
            with pytest.raises(ValueError, match="skill_ids"):
                client.set_agent_assignments("agent/one", skill_ids=value)
        with pytest.raises(ValueError, match="department_id"):
            client.set_agent_assignments("agent/one", department_id="")
        with pytest.raises(ValueError, match="team_id"):
            client.set_agent_assignments("agent/one", team_id="..")
        for agent_id in ("", "  ", ".", ".."):
            with pytest.raises(ValueError, match="agent_id"):
                client.set_agent_assignments(agent_id, tool_ids=["tool"])


def test_delete_agent_wire_contract_is_one_delete_with_no_body():
    # One DELETE of the encoded agent route, no body, and the 204 answer is not
    # mistaken for an agent object: a hard delete has nothing to parse.
    from healthcloud.clients.ams_admin import AmsAdminClient

    calls = []

    def handler(request):
        assert request.method == "DELETE"
        assert str(request.url) == "https://ams.example.test/api/ams/agents/agent%2Fone"
        assert request.headers["Authorization"] == "Bearer private-token"
        assert request.content in (b"", None)
        calls.append(request)
        return httpx.Response(204)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        attach(client, handler)
        assert client.delete_agent("agent/one") is None

    assert len(calls) == 1


def test_delete_agent_rejects_a_bad_id_before_any_request():
    from healthcloud.clients.ams_admin import AmsAdminClient

    def handler(request):  # pragma: no cover - no request may be sent
        raise AssertionError(f"unexpected request {request.method} {request.url}")

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        assert isinstance(client, AmsAdminClient)
        attach(client, handler)
        for agent_id in ("", "  ", ".", ".."):
            with pytest.raises(ValueError, match="agent_id"):
                client.delete_agent(agent_id)


def test_prepare_assignment_update_is_the_single_body_and_validation_source():
    from healthcloud.clients.ams_admin import prepare_assignment_update

    assert prepare_assignment_update(tool_ids=["a", "a", "b"], team_id=None) == {
        "team_id": None,
        "tool_ids": ["a", "b"],
    }
    with pytest.raises(ValueError, match="at least one assignment field"):
        prepare_assignment_update()
    with pytest.raises(ValueError, match="policy_ids"):
        prepare_assignment_update(policy_ids="policy")
