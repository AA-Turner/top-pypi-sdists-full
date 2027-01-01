import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from m2m_scenario import owned_sdk, run_m2m_lifecycle

from healthcloud_tenantadmin import HCTenantAdminSDK


def _sdk(handler):
    sdk = HCTenantAdminSDK(environment="dev", tenant_id="synthetic", access_token="creator-jwt")
    sdk._http._client.close()
    sdk._http._client = httpx.Client(transport=httpx.MockTransport(handler))
    return sdk


def _lifecycle_handler(*, fail_at=None, calls=None, create_override=None, list_override=None, fail_validate_at=None):
    state = {
        "id": "token-1",
        "original": "raw-original-secret",
        "rotated": "raw-rotated-secret",
        "active": "",
        "revoked": False,
    }
    calls = calls if calls is not None else []
    validate_count = 0

    def handler(request):
        nonlocal validate_count
        path = request.url.path
        key = f"{request.method} {path}"
        calls.append(key)
        if path.endswith("/validate"):
            assert "Authorization" not in request.headers
        else:
            assert request.headers.get("Authorization") == "Bearer creator-jwt"
        if fail_at == key:
            return httpx.Response(403 if "revoke" in path else 503, json={"error": "synthetic failure"})
        if key == "POST /m2m-tokens":
            state["active"] = state["original"]
            value = {
                "id": state["id"],
                "token": state["original"],
                "name": "native",
                "scopes": ["devportal:docs:read"],
                "environment": "dev",
                "tenant_id": "synthetic",
                "created_at": "2026-01-01T00:00:00Z",
            }
            value.update(create_override or {})
            return httpx.Response(201, json=value)
        if key == "GET /m2m-tokens":
            value = (
                list_override
                if list_override is not None
                else [{"id": state["id"], "status": "revoked" if state["revoked"] else "active"}]
            )
            return httpx.Response(200, json=value)
        if key == "POST /m2m-tokens/validate":
            validate_count += 1
            if fail_validate_at == validate_count:
                return httpx.Response(503, json={"error": "validate failed"})
            secret = json.loads(request.content)["token"]
            return httpx.Response(200, json={"valid": not state["revoked"] and secret == state["active"], "scopes": []})
        if key == "POST /m2m-tokens/token-1/rotate":
            state["active"] = state["rotated"]
            return httpx.Response(
                200,
                json={
                    "id": state["id"],
                    "token": state["rotated"],
                    "name": "native",
                    "scopes": [],
                    "created_at": "2026-01-01T00:00:01Z",
                },
            )
        if key == "POST /m2m-tokens/token-1/revoke":
            state["revoked"] = True
            return httpx.Response(200, json={"id": state["id"], "name": "native", "revoked": True})
        raise AssertionError(f"Unexpected request: {key}")

    return handler


def test_m2m_outcome_and_wrong_state():
    calls = []
    sdk = _sdk(_lifecycle_handler(calls=calls))
    journal = []
    try:
        assert (
            run_m2m_lifecycle(
                sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev", journal=journal.append
            )
            == "token-1"
        )
    finally:
        sdk.close()
    assert calls.count("POST /m2m-tokens") == 1
    assert calls.count("POST /m2m-tokens/token-1/rotate") == 1
    assert calls.count("POST /m2m-tokens/token-1/revoke") == 1
    assert [entry["outcome"] for entry in journal] == ["created", "rotated", "revoked"]
    assert all("secret" not in json.dumps(entry) for entry in journal)

    sdk = _sdk(
        lambda request: (
            httpx.Response(200, json={"valid": False, "scopes": []})
            if request.url.path.endswith("/validate")
            else _lifecycle_handler()(request)
        )
    )
    try:
        with pytest.raises(AssertionError, match="Original token must be valid"):
            run_m2m_lifecycle(sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev")
    finally:
        sdk.close()


def test_m2m_failure_releases_owned_resources():
    calls = []
    sdk = _sdk(_lifecycle_handler(fail_at="GET /m2m-tokens", calls=calls))
    with pytest.raises(RuntimeError, match="M2M list failed"), owned_sdk(lambda: sdk) as managed:
        run_m2m_lifecycle(managed.tokens, name="native", scopes=["devportal:docs:read"], environment="dev")
    assert calls[-1] == "POST /m2m-tokens/token-1/revoke"
    assert sdk._http._client.is_closed


def test_m2m_fixture_closes_after_assertion_failure():
    sdk = _sdk(_lifecycle_handler(list_override=[]))
    with pytest.raises(AssertionError), owned_sdk(lambda: sdk) as managed:
        run_m2m_lifecycle(managed.tokens, name="native", scopes=["devportal:docs:read"], environment="dev")
    assert sdk._http._client.is_closed


@pytest.mark.parametrize(
    "failure", ["GET /m2m-tokens", "POST /m2m-tokens/token-1/rotate", "POST /m2m-tokens/token-1/revoke"]
)
def test_m2m_fixture_lifecycle(failure):
    calls = []
    journal = []
    sdk = _sdk(_lifecycle_handler(fail_at=failure, calls=calls))
    try:
        with pytest.raises((RuntimeError, AssertionError)):
            run_m2m_lifecycle(
                sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev", journal=journal.append
            )
    finally:
        sdk.close()
    assert calls.count("POST /m2m-tokens") == 1
    assert calls.count("POST /m2m-tokens/token-1/rotate") <= 1
    assert any(entry["token_id"] == "token-1" for entry in journal)


@pytest.mark.parametrize("mode", ["denied", "timeout"])
def test_m2m_create_failure_is_not_retried(mode):
    calls = []
    journal = []

    def handler(request):
        calls.append(f"{request.method} {request.url.path}")
        if mode == "timeout":
            raise httpx.ReadTimeout("synthetic timeout", request=request)
        return httpx.Response(403, json={"error": "creator denied"})

    sdk = _sdk(handler)
    try:
        with pytest.raises(RuntimeError, match="M2M create failed"):
            run_m2m_lifecycle(
                sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev", journal=journal.append
            )
    finally:
        sdk.close()
    assert calls == ["POST /m2m-tokens"]
    assert journal == [{"token_id": "unknown", "outcome": "create-ambiguous-operator-review"}]


def test_m2m_ambiguous_rotation_revokes_once():
    calls = []
    base = _lifecycle_handler(calls=calls)

    def handler(request):
        if request.url.path.endswith("/rotate"):
            calls.append(f"{request.method} {request.url.path}")
            raise httpx.ReadTimeout("synthetic timeout", request=request)
        return base(request)

    sdk = _sdk(handler)
    try:
        with pytest.raises(RuntimeError, match="M2M rotate failed"):
            run_m2m_lifecycle(sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev")
    finally:
        sdk.close()
    assert calls.count("POST /m2m-tokens/token-1/rotate") == 1
    assert calls.count("POST /m2m-tokens/token-1/revoke") == 1


def test_m2m_cleanup_failure_is_reported():
    calls = []
    journal = []
    base = _lifecycle_handler(calls=calls)

    def handler(request):
        if request.url.path == "/m2m-tokens" and request.method == "GET":
            calls.append("GET /m2m-tokens")
            return httpx.Response(503, json={"error": "read failed"})
        if request.url.path.endswith("/revoke"):
            calls.append(f"{request.method} {request.url.path}")
            return httpx.Response(403, json={"error": "cleanup denied"})
        return base(request)

    sdk = _sdk(handler)
    try:
        with pytest.raises(RuntimeError, match="M2M cleanup revoke failed"):
            run_m2m_lifecycle(
                sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev", journal=journal.append
            )
    finally:
        sdk.close()
    assert journal[-1] == {"token_id": "token-1", "outcome": "cleanup-failed-operator-review"}


@pytest.mark.parametrize(
    "create_override,list_override,message",
    [
        ({"id": ""}, None, "omitted token ID"),
        ({"token": ""}, None, "omitted one-time token secret"),
        (None, [], "not listed exactly once"),
        (None, [{"id": "token-1"}, {"id": "token-1"}], "not listed exactly once"),
    ],
)
def test_m2m_malformed_create_or_listing_fails(create_override, list_override, message):
    sdk = _sdk(_lifecycle_handler(create_override=create_override, list_override=list_override))
    try:
        with pytest.raises(AssertionError, match=message):
            run_m2m_lifecycle(sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev")
    finally:
        sdk.close()


@pytest.mark.parametrize("validate_number", [1, 2, 3, 4])
def test_m2m_each_validate_failure_propagates_and_cleans_up(validate_number):
    calls = []
    sdk = _sdk(_lifecycle_handler(calls=calls, fail_validate_at=validate_number))
    try:
        with pytest.raises(RuntimeError, match="M2M validate"):
            run_m2m_lifecycle(sdk.tokens, name="native", scopes=["devportal:docs:read"], environment="dev")
    finally:
        sdk.close()
    assert calls.count("POST /m2m-tokens/token-1/revoke") == 1


def _run_native(tmp_path, marker, fixture="", transport_mode=""):
    root = Path(__file__).resolve().parents[3]
    python_path = [str(root / "packages/pip"), str(root / "packages/pip-tenantadmin")]
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(python_path),
        "HC_INTEGRATION_REPORT_DIR": str(tmp_path),
        "HC_M2M_CREATOR_TOKEN": marker,
        "HC_M2M_FIXTURE": fixture,
        "HC_M2M_ENVIRONMENT": "dev",
    }
    if transport_mode:
        plugin = tmp_path / "m2m_transport_failure.py"
        plugin.write_text(
            "import os, httpx\n"
            "def pytest_configure(config):\n"
            "    def request(self, method, url, **kwargs):\n"
            "        path = httpx.URL(url).path\n"
            "        marker = os.environ['HC_M2M_CREATOR_TOKEN']\n"
            "        if os.environ['HC_M2M_TRANSPORT_MODE'] == 'cleanup' and method == 'POST' and path == '/m2m-tokens':\n"
            "            return httpx.Response(201, json={'id':'token-1','token':marker,'name':'native','scopes':[],'environment':'dev','tenant_id':'synthetic','created_at':'now'}, request=httpx.Request(method,url))\n"
            "        if os.environ['HC_M2M_TRANSPORT_MODE'] == 'cleanup' and path.endswith('/revoke'):\n"
            "            return httpx.Response(200, json={'id':'token-1','name':'native','revoked':True}, request=httpx.Request(method,url))\n"
            "        raise httpx.ReadTimeout(marker, request=httpx.Request(method,url))\n"
            "    httpx.Client.request = request\n",
            encoding="utf-8",
        )
        env.update(
            PYTHONPATH=os.pathsep.join([str(tmp_path), *python_path]),
            PYTEST_PLUGINS="m2m_transport_failure",
            HC_M2M_TRANSPORT_MODE=transport_mode,
        )
    return subprocess.run(
        [sys.executable, str(root / "integration-tests/python/tenantadmin_integration.py")],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_m2m_selection_and_native_results(tmp_path):
    assert _run_native(tmp_path, "synthetic-creator-secret").returncode != 0
    fixture = json.dumps(
        {
            "owned": True,
            "test_mode": True,
            "cleanup_acknowledged": True,
            "tenant_id": "synthetic",
            "token_name_prefix": "native",
            "run_tag": "deny",
            "scopes": ["devportal:docs:read"],
        }
    )
    assert _run_native(tmp_path, "synthetic-creator-secret", fixture, "deny").returncode != 0
    assert len(list(tmp_path.rglob("junit.xml"))) == 2


def test_m2m_diagnostics_are_redacted(tmp_path):
    marker = "synthetic-creator-secret"
    fixture = json.dumps(
        {
            "owned": True,
            "test_mode": True,
            "cleanup_acknowledged": True,
            "tenant_id": "synthetic",
            "token_name_prefix": "native",
            "run_tag": "cleanup",
            "scopes": ["devportal:docs:read"],
        }
    )
    result = _run_native(tmp_path, marker, fixture, "cleanup")
    diagnostics = (
        result.stdout
        + result.stderr
        + "".join(path.read_text() for path in tmp_path.rglob("junit.xml"))
        + "".join(path.read_text() for path in tmp_path.rglob("m2m-cleanup.jsonl"))
    )
    assert result.returncode != 0
    assert marker not in diagnostics
    assert "cleanup-revoked" in diagnostics
