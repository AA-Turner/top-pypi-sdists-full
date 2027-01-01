import httpx
import pytest

from healthcloud.clients.diagnostics import DiagnosticsClient

PATIENT = "synthetic-patient"
OBS = "synthetic-observation"
LOINC = "4548-4"


def fixture_client(payload):
    client = DiagnosticsClient("dev", access_token="synthetic-token")
    client.close()
    client._client = httpx.Client(
        transport=httpx.MockTransport(
            lambda request: (
                httpx.Response(200, json=payload)
                if request.url.path == f"/patients/{PATIENT}/diagnostics"
                else httpx.Response(404, json={})
            )
        )
    )
    return client


def assert_outcome(response):
    assert response.total == len(response.observations)
    matches = [o for o in response.observations if o.observation_id == OBS]
    assert len(matches) == 1 and matches[0].loinc_code == LOINC and matches[0].status == "final"


def test_diagnostics_outcome_and_wrong_state():
    client = fixture_client(
        {
            "total": 1,
            "observations": [{"observation_id": OBS, "loinc_code": LOINC, "display": "HbA1c", "status": "final"}],
        }
    )
    try:
        assert_outcome(client.list_diagnostics(PATIENT))
    finally:
        client.close()
        assert client._client.is_closed


@pytest.mark.parametrize(
    "payload",
    [
        {"total": 0, "observations": []},
        {
            "total": 1,
            "observations": [{"observation_id": "other", "loinc_code": LOINC, "display": "x", "status": "final"}],
        },
        {"total": 2, "observations": [{"observation_id": OBS, "loinc_code": LOINC, "display": "x", "status": "final"}]},
    ],
)
def test_diagnostics_wrong_state_fails(payload):
    client = fixture_client(payload)
    try:
        with pytest.raises(AssertionError):
            assert_outcome(client.list_diagnostics(PATIENT))
    finally:
        client.close()
        assert client._client.is_closed
