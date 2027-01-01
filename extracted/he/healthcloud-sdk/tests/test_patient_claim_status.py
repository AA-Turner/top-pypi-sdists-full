"""SDK transport proof for the payer-side claim status check; no payer calls."""

import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from pydantic import ValidationError

from healthcloud import StediClaimStatusRequest
from healthcloud.clients.patient import PatientClient
from healthcloud.errors import HealthCloudHTTPError

CLAIM_STATUS_REQUEST = {
    "payer_id": "87726",
    "provider": {"organization_name": "Behavioral Services P.C.", "npi": "1999999984"},
    "subscriber": {
        "member_id": "UHC123456",
        "first_name": "Jane",
        "last_name": "Doe",
        "date_of_birth": "19710101",
    },
    "encounter": {
        "beginning_date_of_service": "20250630",
        "end_date_of_service": "20250702",
        "submitted_amount": "267.54",
    },
}
CLAIM_STATUS_RESPONSE = {
    "claims": [
        {
            "claimStatus": {
                "statusCategoryCode": "F1",
                "statusCode": "65",
                "submittedAmount": "267.54",
                "trackingNumber": "0123456789",
            }
        }
    ],
    "controlNumber": "123456789",
    "payer": {"organizationName": "UNITEDHEALTHCARE", "payerIdentification": "87726"},
}


@contextmanager
def synthetic_api(response, status=200):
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
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    client = PatientClient(
        "dev",
        access_token="synthetic-patient-token",
        base_url_override=f"http://127.0.0.1:{server.server_port}",
        timeout=10,
    )
    try:
        yield client, calls
    finally:
        client.close()
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.mark.parametrize("typed", [False, True])
def test_claim_status_sends_one_authenticated_request_and_decodes_payer_response(typed):
    with synthetic_api(CLAIM_STATUS_RESPONSE) as (client, calls):
        request = StediClaimStatusRequest(**CLAIM_STATUS_REQUEST) if typed else CLAIM_STATUS_REQUEST
        result = client.check_claim_status(request)
        assert result.claims[0]["claimStatus"]["statusCategoryCode"] == "F1"
        assert result.payer["payerIdentification"] == "87726"
        assert calls == [
            {"path": "/insurance/claims/status", "auth": "Bearer synthetic-patient-token", "body": CLAIM_STATUS_REQUEST}
        ]


def test_claim_status_rejects_identity_override_and_invalid_coordinates():
    with synthetic_api(CLAIM_STATUS_RESPONSE) as (client, calls):
        with pytest.raises(ValidationError):
            client.check_claim_status({**CLAIM_STATUS_REQUEST, "patient_id": "other"})
        assert calls == []
        with pytest.raises(ValidationError):
            client.check_claim_status(
                {
                    **CLAIM_STATUS_REQUEST,
                    "encounter": {**CLAIM_STATUS_REQUEST["encounter"], "end_date_of_service": "2077-13-99"},
                }
            )
        assert calls == []


@pytest.mark.parametrize("status", [401, 422, 503])
def test_claim_status_http_failures_are_not_success(status):
    with synthetic_api({"error": "synthetic rejection"}, status) as (client, calls):
        with pytest.raises(HealthCloudHTTPError) as error:
            client.check_claim_status(CLAIM_STATUS_REQUEST)
        assert error.value.status_code == status
        assert len(calls) == 1
