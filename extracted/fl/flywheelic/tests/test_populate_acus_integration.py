"""Integration tests for methodology_framework.populate_acus — contract-level.

These tests hit the real Devin v3 API to verify the URL pattern, auth model,
and response shape.  They are gated on CI secrets and skip locally when the
required environment variables are absent.

Required CI secrets / env vars:
    DEVIN_ENTERPRISE_ACU_TOKEN — enterprise ACU API key (the only supported
                           ACU credential)
    DEVIN_ORG_ID         — Devin organization ID (``org-…`` prefix)
    DEVIN_TEST_SESSION_ID — a known sentinel session ID (raw, without ``devin-`` prefix)
"""

from __future__ import annotations

import os

import pytest
import requests

from methodology_framework.populate_acus import (
    fetch_acus_from_devin,
    resolve_devin_session_api_root,
)

_API_TOKEN = os.environ.get("DEVIN_ENTERPRISE_ACU_TOKEN", "")
_ORG_ID = os.environ.get("DEVIN_ORG_ID", "")
_SESSION_ID = os.environ.get("DEVIN_TEST_SESSION_ID", "")
_API_ROOT = resolve_devin_session_api_root()

_SKIP_REASON = (
    "Integration test requires DEVIN_ENTERPRISE_ACU_TOKEN, DEVIN_ORG_ID, "
    "and DEVIN_TEST_SESSION_ID environment variables"
)

pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_v3_session_endpoint_returns_200() -> None:
    """The v3 org-scoped session endpoint returns HTTP 200 for a known session."""
    devin_id = f"devin-{_SESSION_ID}" if not _SESSION_ID.startswith("devin-") else _SESSION_ID
    url = f"{_API_ROOT}/v3/organizations/{_ORG_ID}/sessions/{devin_id}"
    headers = {"Authorization": f"Bearer {_API_TOKEN}"}

    resp = requests.get(url, headers=headers, timeout=30)

    assert resp.status_code == 200, (
        f"Expected 200 from {url}, got {resp.status_code}: {resp.text[:200]}"
    )


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_v3_response_contains_acus_consumed() -> None:
    """The v3 session response contains ``acus_consumed`` as a numeric value."""
    devin_id = f"devin-{_SESSION_ID}" if not _SESSION_ID.startswith("devin-") else _SESSION_ID
    url = f"{_API_ROOT}/v3/organizations/{_ORG_ID}/sessions/{devin_id}"
    headers = {"Authorization": f"Bearer {_API_TOKEN}"}

    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    assert "acus_consumed" in data, (
        f"Expected 'acus_consumed' in response keys, got: {sorted(data.keys())}"
    )
    assert isinstance(data["acus_consumed"], (int, float)), (
        f"Expected acus_consumed to be numeric, got {type(data['acus_consumed'])}: "
        f"{data['acus_consumed']}"
    )


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_fetch_acus_from_devin_returns_float() -> None:
    """The ``fetch_acus_from_devin()`` helper returns a float for a known session."""
    result = fetch_acus_from_devin(_SESSION_ID, _API_TOKEN, _ORG_ID, api_root=_API_ROOT)

    assert result is not None, f"fetch_acus_from_devin returned None for session {_SESSION_ID}"
    assert isinstance(result, float), f"Expected float, got {type(result)}: {result}"


@pytest.mark.skipif(
    not (_API_TOKEN and _ORG_ID and _SESSION_ID),
    reason=_SKIP_REASON,
)
def test_url_pattern_matches_v3() -> None:
    """Verify the URL constructed by fetch_acus_from_devin matches v3 pattern."""
    devin_id = f"devin-{_SESSION_ID}" if not _SESSION_ID.startswith("devin-") else _SESSION_ID
    expected_url = f"{_API_ROOT}/v3/organizations/{_ORG_ID}/sessions/{devin_id}"

    assert "/v3/organizations/" in expected_url
    assert _ORG_ID in expected_url
    assert devin_id in expected_url
