"""Offline native contract coverage for the practitioner profile roundtrip."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from healthcloud.clients.provider import ProviderClient
from healthcloud.errors import HealthCloudHTTPError
from healthcloud.models.generated.provider import UpdatePractitionerRequest

PRACTITIONER_ID = "practitioner-1"
OTHER_ID = "practitioner-2"
TOKEN = "synthetic-practitioner-token"


def _client(handler) -> ProviderClient:
    client = ProviderClient("dev", tenant_id="synthetic-tenant", access_token=TOKEN)
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _record(first_name="Original", practitioner_id=PRACTITIONER_ID):
    return {
        "practitioner_id": practitioner_id,
        "first_name": first_name,
        "last_name": "Provider",
        "specialties": ["family-medicine"],
        "notes": "unchanged-sentinel",
    }


def test_provider_outcome_and_wrong_state():
    state = _record()
    calls = []

    def handler(request):
        calls.append(request)
        assert request.url.path == f"/practitioners/{PRACTITIONER_ID}"
        if request.method == "PATCH":
            state.update(json.loads(request.content))
        return httpx.Response(200, json=state)

    client = _client(handler)
    try:
        original = client.get(PRACTITIONER_ID)
        assert original.practitioner_id == PRACTITIONER_ID
        assert original.first_name == "Original"
        client.update(PRACTITIONER_ID, UpdatePractitionerRequest(first_name="Changed"))
        changed = client.get(PRACTITIONER_ID)
        assert changed.practitioner_id == PRACTITIONER_ID
        assert changed.first_name == "Changed"
        assert changed.last_name == "Provider"
        assert changed.notes == "unchanged-sentinel"
        client.update(PRACTITIONER_ID, UpdatePractitionerRequest(first_name=original.first_name))
        restored = client.get(PRACTITIONER_ID)
        assert restored.first_name == "Original"
        assert restored.notes == "unchanged-sentinel"
        assert [request.method for request in calls] == ["GET", "PATCH", "GET", "PATCH", "GET"]
    finally:
        client.close()
    assert client._client.is_closed


@pytest.mark.parametrize("response_record", [_record(practitioner_id=OTHER_ID), _record(first_name="Original")])
def test_provider_wrong_identity_or_ignored_update_is_not_success(response_record):
    client = _client(lambda _request: httpx.Response(200, json=response_record))
    try:
        observed = client.update(PRACTITIONER_ID, UpdatePractitionerRequest(first_name="Changed"))
        with pytest.raises(AssertionError):
            assert observed.practitioner_id == PRACTITIONER_ID and observed.first_name == "Changed"
    finally:
        client.close()


def test_provider_failure_releases_owned_resources():
    client = _client(lambda _request: httpx.Response(403, json={"message": "denied"}))
    try:
        with pytest.raises(HealthCloudHTTPError):
            client.get(PRACTITIONER_ID)
    finally:
        client.close()
    assert client._client.is_closed


@pytest.mark.parametrize("failure_step", ["initial-read", "mutation", "readback"])
def test_provider_fixture_lifecycle(failure_step):
    state = _record()
    mutation_calls = 0

    def handler(request):
        nonlocal mutation_calls
        if failure_step == "initial-read" and request.method == "GET":
            return httpx.Response(503, json={"message": "synthetic failure"})
        if request.method == "PATCH":
            mutation_calls += 1
            if failure_step == "mutation" and mutation_calls == 1:
                return httpx.Response(503, json={"message": "synthetic failure"})
            state.update(json.loads(request.content))
            return httpx.Response(200, json=state)
        if failure_step == "readback" and state["first_name"] == "Changed":
            return httpx.Response(503, json={"message": "synthetic failure"})
        return httpx.Response(200, json=state)

    client = _client(handler)
    original = None
    try:
        with pytest.raises(HealthCloudHTTPError):
            original = client.get(PRACTITIONER_ID).first_name
            client.update(PRACTITIONER_ID, UpdatePractitionerRequest(first_name="Changed"))
            client.get(PRACTITIONER_ID)
    finally:
        if original is not None and state["first_name"] != original:
            client.update(PRACTITIONER_ID, UpdatePractitionerRequest(first_name=original))
        client.close()
    assert state["first_name"] == "Original"
    assert state["notes"] == "unchanged-sentinel"
    assert client._client.is_closed


def test_provider_restoration_failure_fails_run():
    state = _record()
    patch_count = 0

    def handler(request):
        nonlocal patch_count
        if request.method == "PATCH":
            patch_count += 1
            if patch_count == 2:
                return httpx.Response(503, json={"message": "restore failed"})
            state.update(json.loads(request.content))
        return httpx.Response(200, json=state)

    client = _client(handler)
    try:
        original = client.get(PRACTITIONER_ID).first_name
        client.update(PRACTITIONER_ID, UpdatePractitionerRequest(first_name="Changed"))
        with pytest.raises(HealthCloudHTTPError):
            client.update(PRACTITIONER_ID, UpdatePractitionerRequest(first_name=original))
    finally:
        client.close()


def _run_native(tmp_path, marker):
    root = Path(__file__).resolve().parents[3]
    return subprocess.run(
        [sys.executable, str(root / "integration-tests/python/provider_integration.py")],
        cwd=root,
        env={
            **os.environ,
            "PYTHONPATH": str(root / "packages/pip"),
            "HC_INTEGRATION_REPORT_DIR": str(tmp_path),
            "HC_PRACTITIONER_ACCESS_TOKEN": marker,
        },
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_provider_selection_and_native_results(tmp_path):
    for _ in range(2):
        assert _run_native(tmp_path, "synthetic-provider-secret").returncode != 0
    assert len(list(tmp_path.rglob("junit.xml"))) == 2


def test_provider_diagnostics_are_redacted(tmp_path):
    marker = "synthetic-provider-secret"
    result = _run_native(tmp_path, marker)
    reports = list(tmp_path.rglob("junit.xml"))
    diagnostics = result.stdout + result.stderr + "".join(path.read_text() for path in reports)
    assert result.returncode != 0
    assert marker not in diagnostics
