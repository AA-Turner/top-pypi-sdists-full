"""Real SDK transports; synthetic fixtures only, with no network fallback."""

import copy
import json
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import pytest

from healthcloud.clients.ehr import EhrClient

from .scenario import SECTIONS, load_config, owned_clients, run_scenario

CONFIG = {
    "role": "patient",
    "tenant_id": "synthetic-tenant",
    "patient_id": "synthetic-patient",
    "resource_id": "known-condition",
    "resource_type": "Condition",
    "subject_reference": "Patient/synthetic-patient",
}
ENV = {
    "HC_EHR_ENVIRONMENT": "dev",
    "HC_EHR_FIXTURE": json.dumps(CONFIG),
    "HC_EHR_ACCESS_TOKEN": "private-token",
}
TOKEN = ENV["HC_EHR_ACCESS_TOKEN"]
PAYLOAD = "private-clinical-payload"
RESOURCE = {
    "id": CONFIG["resource_id"],
    "resourceType": "Condition",
    "subject": {"reference": CONFIG["subject_reference"]},
    "text": PAYLOAD,
}
STEPS = ["/connect"] + ["/patients/synthetic-patient/" + key.replace("_", "-") for key in SECTIONS]
STEPS += ["/patients/synthetic-patient/conditions?clinical_status=active", "/patients/synthetic-patient/record"]


@pytest.fixture
def transport():
    clients, requests = [], []

    def factory(handler=None):
        def respond(request):
            requests.append(request)
            path = request.url.path
            assert request.method == "GET"  # Zero clinical mutations.
            assert request.url.host == "dev-api-ehr.health.cloud"
            if path == "/connect":
                assert "authorization" not in request.headers
                data = {"service": "ehr", "status": "connected"}
            else:
                assert request.headers["authorization"] == "Bearer " + TOKEN
                key = path.rsplit("/", 1)[-1].replace("-", "_")
                data = {"patient_id": CONFIG["patient_id"], key: [], "total": 0}
                if key == "record":
                    data = {
                        "patient_id": CONFIG["patient_id"],
                        "resources": {"conditions": [copy.deepcopy(RESOURCE)]},
                        "totals": {"conditions": 1},
                    }
            return handler(request, data) if handler else httpx.Response(200, json=data)

        ehr = EhrClient("dev")
        ehr.close()
        ehr._client = httpx.Client(transport=httpx.MockTransport(respond))
        clients.append(ehr)
        return ehr

    yield factory, clients, requests
    for client in clients:
        client.close()
        assert client._client.is_closed


def execute(transport, handler=None):
    factory, clients, requests = transport
    with owned_clients(ENV, lambda: factory(handler)) as fixture:
        run_scenario(*fixture, ENV)
    return clients, requests


def test_ehr_outcome_and_wrong_state(transport):
    clients, requests = execute(transport)
    assert all(client._client.is_closed for client in clients)
    assert [r.url.raw_path.decode() for r in requests] == STEPS


@pytest.mark.parametrize(
    "fault", ["empty", "wrong-id", "wrong-type", "wrong-subject", "wrong-patient", "duplicate", "missing-resources"]
)
def test_ehr_outcome_rejects_wrong_state(transport, fault):
    def respond(request, data):
        if request.url.path.endswith("/record"):
            resource = data["resources"]["conditions"][0]
            if fault == "empty":
                data["resources"] = {}
            if fault == "wrong-id":
                resource["id"] = "another-resource"
            if fault == "wrong-type":
                resource["resourceType"] = "Observation"
            if fault == "wrong-subject":
                resource["subject"]["reference"] = "Patient/another-patient"
            if fault == "wrong-patient":
                data["patient_id"] = "another-patient"
            if fault == "duplicate":
                data["resources"]["conditions"].append(resource)
            if fault == "missing-resources":
                del data["resources"]
        return httpx.Response(200, json=data)

    with pytest.raises(AssertionError, match="EHR readback failed"):
        execute(transport, respond)
    assert all(client._client.is_closed for client in transport[1])


@pytest.mark.parametrize("section", SECTIONS)
def test_every_retained_section_requires_its_list(transport, section):
    def respond(request, data):
        if request.url.path.endswith("/" + section.replace("_", "-")):
            data[section] = None
        return httpx.Response(200, json=data)

    with pytest.raises(AssertionError, match="EHR readback failed"):
        execute(transport, respond)


@pytest.mark.parametrize("step", range(len(STEPS)))
@pytest.mark.parametrize("status", [401, 403, 503])
def test_ehr_failure_releases_owned_resources(transport, step, status):
    def respond(request, data):
        return (
            httpx.Response(status, json={"error": PAYLOAD, "token": TOKEN})
            if len(transport[2]) == step + 1
            else httpx.Response(200, json=data)
        )

    with pytest.raises(AssertionError, match="EHR readback failed"):
        execute(transport, respond)
    assert len(transport[2]) == step + 1
    assert all(client._client.is_closed for client in transport[1])
    assert all(r.method == "GET" for r in transport[2])


def test_ehr_fixture_lifecycle_cleanup_failure(transport, monkeypatch):
    factory, clients, _ = transport

    def fail_close():
        raise RuntimeError(PAYLOAD)

    with pytest.raises(AssertionError, match="EHR cleanup failed"):
        with owned_clients(ENV, factory):
            original = clients[0].close
            monkeypatch.setattr(clients[0], "close", fail_close)
    monkeypatch.setattr(clients[0], "close", original)


def test_fixture_patient_is_verified_by_the_first_patient_read(transport):
    def respond(request, data):
        if "patient_id" in data:
            data["patient_id"] = "another-patient"
        return httpx.Response(200, json=data)

    with pytest.raises(AssertionError, match="EHR readback failed"):
        execute(transport, respond)
    assert len(transport[2]) == 2  # /connect, then the first patient read fails closed.


@pytest.mark.parametrize(
    "key,value",
    [
        ("HC_EHR_ENVIRONMENT", "prod"),
        ("HC_EHR_ACCESS_TOKEN", ""),
        ("HC_EHR_ACCESS_TOKEN", "   "),
        ("HC_EHR_FIXTURE", "{}"),
    ],
)
def test_missing_configuration_fails_before_clients(key, value):
    called = []
    with pytest.raises((AssertionError, ValueError)):
        with owned_clients({**ENV, key: value}, lambda: called.append(True)):
            pass
    assert not called


@pytest.mark.parametrize(
    "key,value",
    [
        ("role", "provider"),
        ("patient_id", ""),
        ("resource_id", ""),
        ("resource_type", ""),
        ("subject_reference", "Patient/other"),
    ],
)
def test_invalid_fixture_fails_closed(key, value):
    with pytest.raises(AssertionError):
        load_config({**ENV, "HC_EHR_FIXTURE": json.dumps({**CONFIG, key: value})})


def test_read_only_fixture_does_not_require_ownership_flags():
    config = load_config({**ENV, "HC_EHR_FIXTURE": json.dumps({**CONFIG, "owned": False, "exclusive": False})})
    assert config["patient_id"] == CONFIG["patient_id"]


def test_ehr_diagnostics_are_redacted(transport):
    def respond(request, data):
        raise httpx.ConnectError(TOKEN + PAYLOAD)

    with pytest.raises(AssertionError) as error:
        execute(transport, respond)
    diagnostic = "".join(traceback.format_exception(error.value))
    for secret in (TOKEN, PAYLOAD):
        assert secret not in diagnostic


def test_ehr_selection_and_native_results(tmp_path, child_env):
    root = Path(__file__).resolve().parents[4]
    for attempt in range(2):
        result = subprocess.run(
            [sys.executable, str(root / "integration-tests/python/ehr_integration.py")],
            cwd=root,
            env=child_env(HC_INTEGRATION_REPORT_DIR=str(tmp_path), HC_EHR_ACCESS_TOKEN=TOKEN),
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 1
        reports = list(tmp_path.rglob("junit.xml"))
        assert len(reports) == attempt + 1
        for report in reports:
            suites = ET.parse(report).getroot()
            # Both native live tests (known-record readback and the
            # observations/vitals split) must fail closed without credentials.
            assert sum(int(s.get("errors", 0)) + int(s.get("failures", 0)) for s in suites) == 2
            assert sum(int(s.get("skipped", 0)) for s in suites) == 0
            assert TOKEN not in report.read_text()
    # Deliberately unselected live tests are excluded from ordinary collection.
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "packages/pip/tests/ehr"],
        cwd=root,
        env=child_env(),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "test_ehr_known_record" not in result.stdout
    assert "test_ehr_observations_split" not in result.stdout


@pytest.mark.parametrize(
    "method,kwargs,expected",
    [
        ("list_conditions", {"clinical_status": "active"}, {"clinical_status": "active"}),
        ("list_diagnostics", {"code": "1234-5"}, {"code": "1234-5"}),
        ("list_encounters", {"status": "finished"}, {"status": "finished"}),
        ("list_medications", {"resource_type": "MedicationStatement"}, {"resource_type": "MedicationStatement"}),
        ("list_observations", {"category": "social-history"}, {"category": "social-history"}),
        (
            "list_questionnaire_responses",
            {"questionnaire_url": "https://example.invalid/form?a=1&b=2"},
            {"questionnaire_url": "https://example.invalid/form?a=1&b=2"},
        ),
        (
            "list_vitals",
            {"date_from": "2020-01-01", "date_to": "2020-01-02", "type": "heart-rate"},
            {"date_from": "2020-01-01", "date_to": "2020-01-02", "type": "heart-rate"},
        ),
    ],
)
def test_ehr_optional_filters_use_real_transport(transport, method, kwargs, expected):
    factory, _, requests = transport
    with owned_clients(ENV, factory) as (ehr, config):
        ehr.set_access_token(TOKEN)
        getattr(ehr, method)(config["patient_id"], **kwargs)
    assert dict(requests[0].url.params) == expected


def test_native_failure_report_observes_cleanup_without_payloads(tmp_path, child_env):
    root = Path(__file__).resolve().parents[4]
    probe = tmp_path / "test_probe.py"
    probe.write_text("""import json, os
from pathlib import Path
import httpx, pytest
from ehr.scenario import owned_clients, run_scenario
from healthcloud.clients.ehr import EhrClient

@pytest.fixture
def fixture():
    clients = []
    def factory():
        def fail(request):
            raise httpx.ConnectError(os.environ["HC_EHR_ACCESS_TOKEN"])
        client = EhrClient("dev")
        client.close()
        client._client = httpx.Client(transport=httpx.MockTransport(fail))
        clients.append(client)
        return client
    try:
        with owned_clients(os.environ, factory) as owned:
            yield owned
    finally:
        Path(os.environ["CLEANUP_RESULT"]).write_text(json.dumps([c._client.is_closed for c in clients]))

def test_readback(fixture):
    run_scenario(*fixture, os.environ)
""")
    report, cleanup = tmp_path / "junit.xml", tmp_path / "cleanup.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--tb=short",
            "--no-showlocals",
            str(probe),
            "--junitxml=" + str(report),
        ],
        cwd=root,
        env=child_env(**ENV, PYTHONPATH=str(root / "packages/pip/tests"), CLEANUP_RESULT=str(cleanup)),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 1
    assert json.loads(cleanup.read_text()) == [True]
    diagnostic = result.stdout + result.stderr + report.read_text()
    assert "EHR readback failed" in diagnostic
    for secret in (TOKEN, PAYLOAD):
        assert secret not in diagnostic
