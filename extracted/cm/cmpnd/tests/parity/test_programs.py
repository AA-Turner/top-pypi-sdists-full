"""cmpnd-serve programs API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/programs_spec.rb`.

This suite doesn't seed data; it verifies shape, 401, and 404 — the
data-dependent paths (which needed seeded optimization runs) are covered
by the integration suite.

Not covered here:
- The user-attribution test that POSTs a trace and inspects
  Program.created_by_user_id (a Rails ActiveRecord-internal concern).
- The :id/execution-stats / usage-history / traces value tests that
  depend on a seeded program; structural shape only here.
"""

from __future__ import annotations

import pytest


@pytest.mark.parity
def test_registry_requires_authentication(anon_client) -> None:
    resp = anon_client.get("/api/v1/programs/registry")
    assert resp.status_code == 401


@pytest.mark.parity
def test_registry_returns_paginated_shape(auth_client) -> None:
    resp = auth_client.get("/api/v1/programs/registry")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("programs"), list)


@pytest.mark.parity
def test_registry_404_unknown_id(auth_client) -> None:
    resp = auth_client.get("/api/v1/programs/registry/99999999")
    assert resp.status_code == 404


@pytest.mark.parity
def test_v2_returns_array(auth_client) -> None:
    resp = auth_client.get("/api/v1/programs/v2")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("programs"), list)


@pytest.mark.parity
def test_v2_show_404_for_missing(auth_client) -> None:
    resp = auth_client.get("/api/v1/programs/nonexistent_program_zzz")
    assert resp.status_code == 404
