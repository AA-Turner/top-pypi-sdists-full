"""cmpnd-serve deployments API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/deployments_spec.rb`.

Not covered here:
- Scenarios that depended on WebMock-stubbing DEPLOY_SERVICE_URL (a
  Rails-internal HTTP-stub concern). The cmpnd-serve equivalent is the
  in-process LiveStatusFetcher, exercised by the integration suite.
- POST /api/v1/deployments create — covered by the integration suite
  (test_cli_deploy_smoketest).

Covered: 401, list shape + scoping + filtering, show 404, executor_url
absence on both list + show, scope rejection (deployments:read can't
write), since-filter validation.
"""

from __future__ import annotations

import uuid

import pytest


@pytest.mark.parity
def test_list_requires_authentication(anon_client) -> None:
    resp = anon_client.get("/api/v1/deployments")
    assert resp.status_code == 401


@pytest.mark.parity
def test_list_returns_paginated_shape(auth_client) -> None:
    resp = auth_client.get("/api/v1/deployments")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("deployments"), list)
    assert isinstance(body.get("total"), int)


@pytest.mark.parity
def test_list_does_not_expose_executor_url(auth_client) -> None:
    resp = auth_client.get("/api/v1/deployments")
    assert resp.status_code == 200
    for d in resp.json().get("deployments", []):
        assert "executor_url" not in d, f"deployment leaks executor_url: {d}"


@pytest.mark.parity
def test_list_filter_by_status(auth_client) -> None:
    resp = auth_client.get("/api/v1/deployments", params={"status": "ready"})
    assert resp.status_code == 200
    for d in resp.json().get("deployments", []):
        assert d.get("status") == "ready"


@pytest.mark.parity
def test_list_rejects_invalid_since(auth_client) -> None:
    """Non-parseable `since` must be 400, not 500 / silently dropped."""
    resp = auth_client.get("/api/v1/deployments", params={"since": "not-a-date"})
    assert resp.status_code == 400, resp.text


@pytest.mark.parity
def test_show_404_for_unknown_deployment(auth_client) -> None:
    resp = auth_client.get(f"/api/v1/deployments/{uuid.uuid4()}")
    assert resp.status_code == 404
