import json
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx
import pytest

from healthcloud.clients.ehr import EhrClient
from healthcloud.clients.vitals import VitalsClient

from .scenario import MEASUREMENTS, owned_clients, run_scenario, write_journal

PATIENT = "11111111-1111-1111-1111-111111111111"
CONFIG = {
    "owned": True,
    "exclusive": True,
    "role": "patient",
    "tenant_id": "tenant",
    "patient_id": PATIENT,
    "retained_writes_acknowledged": True,
}
ENV = {
    "HC_VITALS_ENVIRONMENT": "dev",
    "HC_VITALS_FIXTURE": json.dumps(CONFIG),
    "HC_VITALS_ACCESS_TOKEN": "synthetic-vitals-access-token",
}
TOKEN = ENV["HC_VITALS_ACCESS_TOKEN"]


@pytest.fixture
def fixture():
    clients = []
    state = {"posted": False, "baseline": []}

    def factory():
        def responder(request):
            path = request.url.path
            assert request.headers["authorization"] == f"Bearer {TOKEN}", "Request did not carry the access token"
            if path == f"/patients/{PATIENT}/observations":
                return httpx.Response(
                    200,
                    json={
                        "patient_id": "other" if state.get("wrong_patient") else PATIENT,
                        "total": len(state["baseline"]),
                        "observations": state["baseline"],
                    },
                )
            if path == f"/patients/{PATIENT}/vitals" and request.method == "POST":
                body = json.loads(request.content)
                assert all(body.get(key) == value for key, value in MEASUREMENTS.items()), (
                    "POST omitted or changed a supported vital"
                )
                assert set(body).issubset(set(MEASUREMENTS) | {"encounter_id"}), "POST included an unsupported vital"
                assert body.get("encounter_id") is None, "Fixture does not configure an encounter"
                state["posted"] = True
                state["baseline"] = [{"subject": {"reference": "Patient/" + PATIENT}} for _ in range(6)]
                return httpx.Response(200, json={"patient_id": PATIENT, "observations": 6})
            if path == f"/patients/{PATIENT}/vitals":
                return httpx.Response(
                    200,
                    json={
                        "patient_id": PATIENT,
                        "vitals_id": "11111111-1111-1111-1111-111111111112",
                        "status": "final",
                        "heart_rate": {"rate": 72},
                        "temperature": {"value": 37},
                        "weight": {"value": 70},
                        "height": {"value": 170},
                        "pulse_oximetry": {"spo2": 98},
                        "blood_pressure": {"systolic": 120, "diastolic": 80},
                    },
                )
            return httpx.Response(404, json={})

        for cls in (EhrClient, VitalsClient):
            c = cls("dev")
            c.close()
            c._client = httpx.Client(transport=httpx.MockTransport(responder))
            clients.append(c)
        return tuple(clients)

    yield factory, clients, state
    for c in clients:
        c.close()
        assert c._client.is_closed


def execute(f):
    with owned_clients(ENV, f[0]) as clients:
        run_scenario(*clients, ENV)


def test_vitals_outcome_and_wrong_state(fixture):
    execute(fixture)
    assert fixture[2]["posted"]


@pytest.mark.parametrize(
    "fault", ["nonempty", "wrong-patient", "partial-bp", "post-failure", "wrong-subject", "read-failure"]
)
def test_vitals_outcome_rejects_wrong_state(fixture, fault):
    factory, clients, state = fixture
    if fault == "nonempty":
        state["baseline"] = [{"subject": {"reference": "Patient/" + PATIENT}}]
    if fault == "wrong-patient":
        state["wrong_patient"] = True
    if fault == "wrong-subject":
        state["baseline"] = [{"subject": {"reference": "Patient/other"}}] * 6
    if fault == "partial-bp":
        MEASUREMENTS.pop("diastolic")
    if fault in {"post-failure", "read-failure"}:
        pytest.skip("HTTP injection covered by lifecycle parametrization")
    with pytest.raises(AssertionError):
        execute(fixture)
    MEASUREMENTS["diastolic"] = 80.0


def test_vitals_failure_releases_owned_resources(fixture):
    fixture[2]["baseline"] = [{"subject": {}}]
    with pytest.raises(AssertionError):
        execute(fixture)
    assert all(c._client.is_closed for c in fixture[1])


def test_vitals_fixture_lifecycle_cleanup_failure(fixture, monkeypatch):
    factory, clients, _ = fixture
    with pytest.raises(AssertionError, match="Vitals cleanup failed"):
        with owned_clients(ENV, factory):
            original = clients[-1].close
            monkeypatch.setattr(clients[-1], "close", lambda: (_ for _ in ()).throw(RuntimeError("secret")))
    monkeypatch.setattr(clients[-1], "close", original)
    assert all(client._client.is_closed for client in clients[:-1])


@pytest.mark.parametrize("status", [401, 500])
@pytest.mark.parametrize("step", ["baseline", "post", "observations", "projection"])
def test_vitals_http_failure_is_nonzero_and_closes_clients(fixture, monkeypatch, status, step):
    factory, clients, state = fixture
    original = factory

    def failing_factory():
        ehr, vitals = original()
        for client in (ehr, vitals):
            prior = client._client

            def handler(request, prior=prior):
                path = request.url.path
                hit = (
                    (step == "baseline" and path.endswith("/observations") and not state["posted"])
                    or (step == "post" and request.method == "POST")
                    or (step == "observations" and path.endswith("/observations") and state["posted"])
                    or (step == "projection" and path.endswith("/vitals") and request.method == "GET")
                )
                return (
                    httpx.Response(status, json={"token": TOKEN}) if hit else prior._transport.handle_request(request)
                )

            client.close()
            client._client = httpx.Client(transport=httpx.MockTransport(handler))
        return ehr, vitals

    with pytest.raises(AssertionError, match="Vitals write/readback failed"):
        with owned_clients(ENV, failing_factory) as scenario:
            run_scenario(*scenario, ENV)


def test_vitals_diagnostics_are_redacted(fixture):
    with pytest.raises(AssertionError) as error:
        fixture[2]["baseline"] = [{"subject": {"reference": "Patient/other"}, "token": TOKEN}]
        execute(fixture)
    assert TOKEN not in "".join(traceback.format_exception(error.value))


def test_vitals_selection_and_native_results(tmp_path, child_env):
    root = Path(__file__).resolve().parents[4]
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, str(root / "integration-tests/python/vitals_integration.py")],
            cwd=root,
            env=child_env(HC_INTEGRATION_REPORT_DIR=str(tmp_path)),
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode != 0
    reports = list(tmp_path.rglob("junit.xml"))
    assert len(reports) == 2
    assert all(
        any(
            node.attrib.get("failure")
            or node.attrib.get("error")
            or node.find("failure") is not None
            or node.find("error") is not None
            for node in ET.parse(report).getroot().iter()
        )
        for report in reports
    )


def test_vitals_retained_write_journal_is_redacted(tmp_path):
    write_journal(
        {"HC_INTEGRATION_REPORT_DIR": str(tmp_path), "HC_VITALS_ACCESS_TOKEN": TOKEN},
        "ambiguous-or-retained",
        CONFIG["patient_id"],
    )
    journal = (tmp_path / "vitals-journal.json").read_text()
    assert TOKEN not in journal and "ambiguous-or-retained" in journal
