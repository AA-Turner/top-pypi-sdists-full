import json
from dataclasses import asdict
from pathlib import Path

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.config import SERVICES, HCSDKConfig, normalize_base_url
from healthcloud.errors import HealthCloudHTTPError
from healthcloud.http import APIClient

CASES = json.loads((Path(__file__).parents[3] / "sdk-metadata/service-url-cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("value,expected", CASES["valid"])
def test_normalization_contract(value, expected):
    assert normalize_base_url(value) == expected


@pytest.mark.parametrize("value", CASES["invalid"])
def test_invalid_urls_fail_before_lazy_construction_without_echo(value):
    with pytest.raises(ValueError) as error:
        HCSDK(ams_base_url_override=value)
    assert "secret" not in str(error.value)
    assert "example.test" not in str(error.value)
    with pytest.raises(ValueError):
        APIClient("dev", "ams", base_url_override=value)


@pytest.mark.parametrize(
    "alias,service",
    [("ams_base_url_override", "ams"), ("mcp_base_url_override", "mcp"), ("connectors_gateway_url", "connectors")],
)
def test_existing_arguments_share_canonical_config_and_conflicts_are_explicit(alias, service):
    url = "https://example.test/api"
    with HCSDK(**{alias: url + "/"}, base_url_overrides={service: url}) as sdk:
        assert sdk.config.base_url_overrides == {service: url}
        assert getattr(sdk.config, alias) == url
    with pytest.raises(ValueError, match="Conflicting"):
        HCSDK(**{alias: url}, base_url_overrides={service: url + "/other"})


@pytest.mark.parametrize("value", [{"unknown": "https://example.test"}, {"ams": ""}, {"ams": None}, [], "bad"])
def test_invalid_override_maps_fail_early(value):
    with pytest.raises(ValueError):
        HCSDK(base_url_overrides=value)


def test_config_is_usable_and_input_mutation_does_not_change_lazy_clients():
    overrides = {"ams": "https://example.test/api/ams/"}
    config = HCSDKConfig(base_url_overrides=overrides)
    with HCSDK(**asdict(config)) as sdk, HCSDK() as default:
        overrides["ams"] = "https://other.test"
        sdk.config.base_url_overrides["ams"] = "https://third.test"
        sdk.set_access_token("rotated")
        assert sdk.ams_admin.base_url == "https://example.test/api/ams"
        assert sdk.ams_admin.access_token == "rotated"
        assert sdk.ams.base_url == sdk.ams_admin.base_url
        assert default.ams.base_url == "https://dev-ams-services.health.cloud/api/ams"


@pytest.mark.parametrize(
    "attribute,service",
    [
        ("patient", "patient"),
        ("assistant", "patient"),
        ("communications", "patient"),
        ("ams", "ams"),
        ("ams_admin", "ams"),
        ("fieldagent", "fieldagent"),
        ("vitals", "vitals"),
        ("diagnostics", "diagnostics"),
        ("appointments", "appointments"),
        ("person", "person"),
        ("provider", "provider"),
        ("graph", "graph"),
        ("analytics", "analytics"),
        ("ehr", "ehr"),
        ("rppg", "rppg"),
        ("session", "session"),
        ("telehealth", "telehealth"),
    ],
)
def test_all_facade_builders_send_to_selected_base(attribute, service):
    with HCSDK(base_url_overrides={service: "https://example.test/prefix/"}, access_token="synthetic") as sdk:
        client = getattr(sdk, attribute)
        client._client.close()
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(200, json={})

        client._client = httpx.Client(transport=httpx.MockTransport(handler))
        client.request("GET", "probe")
        assert str(calls[0].url) == "https://example.test/prefix/probe"
        if attribute not in {"ams", "assistant", "rppg", "session"}:
            assert calls[0].headers["Authorization"] == "Bearer synthetic"


def test_public_authenticated_and_connectivity_operations_share_ams_override(respx_mock):
    base = "https://example.test/custom/api/ams"
    public = respx_mock.get(base + "/application/agents/tenant").respond(200, json={"public": [], "orchestrator": []})
    admin = respx_mock.get(base + "/agents/agent").respond(
        200, json={"id": "agent", "tenant_id": "tenant", "name": "Test", "type": "Application"}
    )
    connect = respx_mock.get(base + "/connect").respond(200, json={"status": "connected", "service": "ams"})
    with HCSDK(ams_base_url_override=base + "/", access_token="synthetic") as sdk:
        sdk.ams.get_agents_for_tenant("tenant")
        sdk.ams_admin.get_agent("agent")
        sdk.connectivity.connect("ams")
    assert "Authorization" not in public.calls.last.request.headers
    assert admin.calls.last.request.headers["Authorization"] == "Bearer synthetic"
    assert "Authorization" not in connect.calls.last.request.headers


# Analytics is platform-admin only on every route: it has no unauthenticated /connect to probe.
@pytest.mark.parametrize("service", [s for s in SERVICES if s != "analytics"])
def test_connectivity_uses_each_service_override(service, respx_mock):
    route = respx_mock.get("https://example.test/prefix/connect").respond(
        200, json={"status": "connected", "service": service}
    )
    with HCSDK(base_url_overrides={service: "https://example.test/prefix"}) as sdk:
        sdk.connectivity.connect(service)
    assert route.called


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_redirects_fail_without_following_or_leaking_response(status, respx_mock):
    initial = respx_mock.post("https://example.test/api/write").respond(
        status, headers={"Location": "https://user:secret@other.test/?token=secret"}, text="secret"
    )
    target = respx_mock.get("https://other.test/").respond(200)
    client = APIClient("dev", "ams", "synthetic", base_url_override="https://example.test/api/")
    try:
        with pytest.raises(HealthCloudHTTPError) as error:
            client.post("/write", json={"value": 1})
        assert error.value.status_code == status
        assert "secret" not in str(error.value)
        assert error.value.response_text is None
        assert initial.call_count == 1 and not target.called
    finally:
        client.close()


@pytest.mark.parametrize(
    "path", ["../escape", "/%2e%2e/escape", "//other.test", "https://other.test", "/a\\b", "/a?token=secret"]
)
def test_paths_cannot_escape_selected_base(path):
    client = APIClient("dev", "ams", base_url_override="https://example.test/api")
    try:
        with pytest.raises(ValueError, match="request path"):
            client.get(path)
    finally:
        client.close()


def test_lazy_connector_factory_receives_selected_gateway_and_rotated_token(respx_mock):
    route = respx_mock.post("https://example.test/prefix/connectors/nppes/probe").respond(200, json={})
    with HCSDK(base_url_overrides={"connectors": "https://example.test/prefix/"}) as sdk:
        sdk.set_access_token("synthetic")
        client = sdk.connectors.nppes.create_client()
        client._post_raw("/connectors/nppes/probe", {})
        sdk.set_access_token("rotated")
        client._post_raw("/connectors/nppes/probe", {})
    assert route.call_count == 2
    assert route.calls.last.request.headers["Authorization"] == "Bearer rotated"


def test_connector_redirect_body_and_location_are_not_exposed(respx_mock):
    from healthcloud.connectors.base import ConnectorClient

    route = respx_mock.post("https://example.test/prefix/probe").respond(
        307, text="secret", headers={"Location": "https://user:secret@other.test"}
    )
    client = ConnectorClient("https://example.test/prefix/", access_token="synthetic")
    try:
        with pytest.raises(HealthCloudHTTPError) as error:
            client._post_raw("/probe", {})
        assert error.value.status_code == 307
        assert error.value.response_text is None
        assert "secret" not in str(error.value)
        assert route.call_count == 1
    finally:
        client.close()


def test_real_http_transport_refuses_redirect_before_sending_to_target(monkeypatch):
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    paths = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            paths.append(self.path)
            self.send_response(307)
            self.send_header("Location", "/target?token=synthetic-secret")
            self.end_headers()

    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    client = APIClient("dev", "ams", "synthetic", base_url_override=f"http://127.0.0.1:{server.server_port}/api/ams/")
    try:
        with pytest.raises(HealthCloudHTTPError, match="redirects are not allowed"):
            client.get("/probe")
        assert paths == ["/api/ams/probe"]
    finally:
        client.close()
        server.shutdown()
        server.server_close()
        thread.join()
