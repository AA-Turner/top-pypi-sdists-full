import json
import os
import subprocess
import sys
from pathlib import Path

import httpx

from healthcloud.clients.patient import PatientClient


def test_dependents_outcome_and_wrong_state():
    rows = [{"id": "unrelated", "first_name": "Keep"}]
    owned = "owned-id"

    def reply(request):
        nonlocal rows
        if request.method == "GET":
            return httpx.Response(200, json={"dependents": rows})
        if request.method == "POST":
            rows.append({"id": owned, **json.loads(request.content)})
            return httpx.Response(200, json={"id": owned})
        if request.method == "PUT":
            rows = [{**x, **json.loads(request.content)} if x["id"] == owned else x for x in rows]
            return httpx.Response(200, json={"id": owned})
        if request.method == "DELETE":
            rows = [x for x in rows if x["id"] != owned]
            return httpx.Response(200, json={"deleted": True})
        return httpx.Response(404)

    c = PatientClient("dev", access_token="synthetic")
    c.close()
    c._client = httpx.Client(transport=httpx.MockTransport(reply))
    try:
        created = c.save_dependent(
            {"first_name": "Owned", "last_name": "Run", "dob": "2010-01-01", "relationship": "child"}
        )
        assert created["id"] == owned
        assert any(x["id"] == owned for x in c.list_dependents()["dependents"])
        c.save_dependent({"first_name": "Updated"}, owned)
        assert any(x["id"] == owned and x["first_name"] == "Updated" for x in c.list_dependents()["dependents"])
        c.delete_dependent(owned)
        assert owned not in [x["id"] for x in c.list_dependents()["dependents"]] and rows[0]["id"] == "unrelated"
    finally:
        c.close()
        assert c._client.is_closed


def test_dependents_failure_releases_owned_resources():
    deleted = []

    def reply(request):
        if request.method == "POST":
            return httpx.Response(200, json={"id": "owned-id"})
        if request.method == "DELETE":
            deleted.append(request.url.path)
            return httpx.Response(200, json={"deleted": True})
        return httpx.Response(500, json={})

    c = PatientClient("dev", access_token="synthetic")
    c.close()
    c._client = httpx.Client(transport=httpx.MockTransport(reply))
    owned = None
    try:
        owned = c.save_dependent({"first_name": "Owned"})["id"]
        raise AssertionError("injected readback failure")
    except AssertionError:
        pass
    finally:
        if owned:
            c.delete_dependent(owned)
        c.close()
    assert deleted == ["/patients/dependents/owned-id"] and c._client.is_closed


def test_dependents_native_preflight_isolated_junit_and_redacted(tmp_path):
    root = Path(__file__).resolve().parents[3]
    marker = "do-not-leak-dependent-secret"
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, str(root / "integration-tests/python/dependents_integration.py")],
            cwd=root,
            env={
                **os.environ,
                "PYTHONPATH": str(root / "packages/pip"),
                "HC_INTEGRATION_REPORT_DIR": str(tmp_path),
                "HC_DEPENDENTS_PASSWORD": marker,
            },
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode != 0
    reports = list(tmp_path.rglob("junit.xml"))
    assert len(reports) == 2
    assert marker not in ("".join(report.read_text() for report in reports))
