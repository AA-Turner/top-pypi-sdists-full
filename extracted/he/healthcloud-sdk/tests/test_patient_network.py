"""SDK transport proof against a synthetic HTTP server; no payer/directory calls."""

import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from time import sleep

import pytest
from pydantic import ValidationError

from healthcloud import CheckInsuranceNetworkRequest
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError
from healthcloud.models.generated.patient import AddInsuranceRequest, AddInsuranceResponse

CHECK_ID = "12345678-1234-4234-8234-123456789abc"
NETWORK_REQUEST = {
    "request_id": CHECK_ID,
    "coverage_id": "coverage-1",
    "provider_npi": "1234567890",
    "plan_graph_id": "NY:2026:synthetic-plan",
}
NETWORK_RESPONSE = {
    "check_id": CHECK_ID,
    "checked_at": "2026-11-17T12:00:00Z",
    "coverage_id": "coverage-1",
    "provider_npi": "1234567890",
    "status": "completed",
    "network_status": "in_network",
    "reason": "directory_membership",
    "plan": {"id": "NY:2026:synthetic-plan", "name": "Synthetic plan"},
    "source": "graph.listProviderPlans",
    "evidence": [{"network_graph_id": "synthetic-network", "network_id": "network-1"}],
}


@contextmanager
def synthetic_api(response, status=200, *, delay=0, timeout=30):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(
                {
                    "path": self.path,
                    "auth": self.headers.get("Authorization"),
                    "body": json.loads(self.rfile.read(int(self.headers["Content-Length"]))),
                }
            )
            sleep(delay)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            try:
                self.wfile.write(json.dumps(response).encode())
            except BrokenPipeError, ConnectionResetError, ConnectionAbortedError:
                pass  # The timeout case deliberately closes its socket.

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    client = PatientClient(
        "dev",
        access_token="synthetic-patient-token",
        base_url_override=f"http://127.0.0.1:{server.server_port}",
        timeout=timeout,
    )
    try:
        yield client, calls
    finally:
        client.close()
        server.shutdown()
        server.server_close()
        thread.join()


def test_public_network_method_name_has_no_legacy_alias():
    assert callable(PatientClient.check_provider_network)
    assert not hasattr(PatientClient, "check_insurance_network")


@pytest.mark.parametrize("typed", [False, True])
def test_network_sends_one_authenticated_check_and_decodes_safe_evidence(typed):
    with synthetic_api(NETWORK_RESPONSE) as (client, calls):
        request = CheckInsuranceNetworkRequest(**NETWORK_REQUEST) if typed else NETWORK_REQUEST
        result = client.check_provider_network(request)
        normalized = result.model_dump(mode="json", by_alias=True, exclude_none=True)
        assert normalized["check_id"] == NETWORK_REQUEST["request_id"]
        assert normalized["coverage_id"] == "coverage-1"
        assert result.network_status == "in_network"
        assert result.plan.id == "NY:2026:synthetic-plan"
        assert result.evidence[0].network_id == "network-1"
        assert calls == [
            {"path": "/insurance/network", "auth": "Bearer synthetic-patient-token", "body": NETWORK_REQUEST}
        ]


@pytest.mark.parametrize("context", [None, "coverage-v1"])
def test_eligibility_opt_in_keeps_empty_body_and_same_check_coverage(context):
    response = {"status": "eligible", "reason": "active_coverage", "checked_at": "2026-11-17T12:00:00Z"}
    if context:
        response["coverage_id"] = "coverage-1"
    with synthetic_api(response) as (client, calls):
        result = client.check_insurance_eligibility(insurance_context=context)
        assert result.coverage_id == ("coverage-1" if context else None)
        assert calls[0]["body"] == {}
        assert calls[0]["auth"] == "Bearer synthetic-patient-token"
        assert calls[0]["path"] == "/insurance/eligibility" + ("?insurance_context=coverage-v1" if context else "")
        assert len(calls) == 1


def test_eligibility_opts_into_typed_plan_details_in_the_same_request():
    response = {
        "status": "eligible",
        "reason": "active_coverage",
        "checked_at": "2026-11-17T12:00:00Z",
        "plan_details": {"plan_name": "Synthetic PPO", "effective_date": "2026-01-01", "member_id": "discard"},
    }
    with synthetic_api(response) as (client, calls):
        result = client.check_insurance_eligibility(plan_details="include")
        assert result.plan_details.plan_name == "Synthetic PPO"
        assert result.plan_details.effective_date.isoformat() == "2026-01-01"
        assert "discard" not in result.model_dump_json()
        assert calls == [
            {
                "path": "/insurance/eligibility?plan_details=include",
                "auth": "Bearer synthetic-patient-token",
                "body": {},
            }
        ]


@pytest.mark.parametrize("context", [None, "coverage-v1"])
def test_save_opt_in_retains_ids_without_another_save(context):
    response = {"coverages_created": 1}
    if context:
        response["coverage_ids"] = ["coverage-1"]
    with synthetic_api(response, 201) as (client, calls):
        result = client.add_insurance(
            AddInsuranceRequest(member_id="synthetic-member", payer_name="Synthetic payer"),
            insurance_context=context,
        )
        assert result.coverage_ids == (["coverage-1"] if context else None)
        assert result.to_dict().get("coverage_ids") == (["coverage-1"] if context else None)
        if not context:
            assert "coverage_ids" not in result.to_dict()
        assert calls[0]["path"] == "/patients/insurance" + ("?insurance_context=coverage-v1" if context else "")
        assert len(calls) == 1


def test_network_rejects_identity_override_and_unknown_raw_vendor_data():
    with synthetic_api({**NETWORK_RESPONSE, "raw_vendor_payload": {"member_id": "synthetic"}}) as (client, calls):
        with pytest.raises(ValidationError):
            client.check_provider_network({**NETWORK_REQUEST, "patient_id": "other"})
        assert calls == []
        with pytest.raises(ValidationError):
            client.check_provider_network(NETWORK_REQUEST)
        assert len(calls) == 1


@pytest.mark.parametrize("status", [401, 409, 503])
def test_network_http_failures_are_not_success_or_automatic_retries(status):
    with synthetic_api({"error": "synthetic rejection"}, status) as (client, calls):
        with pytest.raises(HealthCloudHTTPError) as error:
            client.check_provider_network(NETWORK_REQUEST)
        assert error.value.status_code == status
        assert len(calls) == 1


def test_network_timeout_propagates_without_eligibility_or_retry():
    with synthetic_api(NETWORK_RESPONSE, delay=0.25, timeout=0.05) as (client, calls):
        with pytest.raises(HealthCloudNetworkError):
            client.check_provider_network(NETWORK_REQUEST)
        assert len(calls) == 1


def test_legacy_positional_save_result_preserves_default_serialization():
    result = AddInsuranceResponse(1, "patient-1", "patient-1")
    assert result.to_dict() == {
        "coverages_created": 1,
        "patient_id": "patient-1",
        "fhir_patient_id": "patient-1",
    }


@pytest.mark.parametrize("operation", ["save", "eligibility"])
def test_unknown_context_is_rejected_before_sending_a_request(operation):
    with synthetic_api(NETWORK_RESPONSE) as (client, calls):
        with pytest.raises(ValueError, match="insurance_context"):
            if operation == "save":
                client.add_insurance(
                    AddInsuranceRequest(member_id="synthetic-member", payer_name="Synthetic payer"),
                    insurance_context="next-version",
                )
            else:
                client.check_insurance_eligibility(insurance_context="next-version")
        assert calls == []
