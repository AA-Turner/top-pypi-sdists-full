from healthcloud.clients.diagnostics import DiagnosticsClient
from healthcloud.models.generated.diagnostics import RapidTestRequest, ScanUploadUrlRequest


def _client():
    return DiagnosticsClient("dev", access_token="token")


def test_list_diagnostics_uses_patient_id_path(monkeypatch):
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        return {"observations": [], "total": 0}

    client = _client()
    monkeypatch.setattr(client, "get", fake_get)

    client.list_diagnostics("patient-123")

    assert calls["path"] == "/patients/patient-123/diagnostics"


def test_lookup_by_gs1_uses_patient_id_path(monkeypatch):
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        calls["params"] = kwargs.get("params")
        return {}

    client = _client()
    monkeypatch.setattr(client, "get", fake_get)

    client.lookup_by_gs1("patient-123", "00012345678905")

    assert calls["path"] == "/patients/patient-123/diagnostics/lookup"
    assert calls["params"] == {"gs1": "00012345678905"}


def test_get_scan_upload_url_uses_patient_id_path(monkeypatch):
    calls = {}

    def fake_post(path, **kwargs):
        calls["path"] = path
        calls["json"] = kwargs.get("json")
        return {}

    client = _client()
    monkeypatch.setattr(client, "post", fake_post)

    client.get_scan_upload_url("patient-123", ScanUploadUrlRequest(test_id="00000000-0000-0000-0000-000000000001"))

    assert calls["path"] == "/patients/patient-123/diagnostics/scan-upload-url"


def test_get_test_result_uses_patient_id_path(monkeypatch):
    calls = {}

    def fake_get(path, **kwargs):
        calls["path"] = path
        return {"success": True, "data": {"testID": "test-1"}, "message": "Success", "code": 0}

    client = _client()
    monkeypatch.setattr(client, "get", fake_get)

    client.get_test_result("patient-123", "test-1")

    assert calls["path"] == "/patients/patient-123/diagnostics/test-1"


def test_create_rapid_test_uses_patient_id_path(monkeypatch):
    """A field agent/provider records a test for a patient they are not
    authenticated as — the backend allows this for non-PATIENT-pool callers."""
    calls = {}

    def fake_post(path, **kwargs):
        calls["path"] = path
        return {"test_id": "test-1", "fhir_id": "obs-1", "type": "covid19", "result": "negative", "status": "final"}

    client = _client()
    monkeypatch.setattr(client, "post", fake_post)

    client.create_rapid_test("patient-123", RapidTestRequest(type="covid19", result="negative"))

    assert calls["path"] == "/patients/patient-123/diagnostics/rapid-tests"
