"""cmpnd-serve modules API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/modules_spec.rb`.

This suite doesn't seed traces. The data-shape assertions use the public
read surface and accept any non-error response with the right shape.
"""

from __future__ import annotations

import pytest


@pytest.mark.parity
def test_list_requires_authentication(anon_client) -> None:
    resp = anon_client.get("/api/v1/modules")
    assert resp.status_code == 401


@pytest.mark.parity
def test_list_returns_array(auth_client) -> None:
    resp = auth_client.get("/api/v1/modules")
    assert resp.status_code == 200
    body = resp.json()
    # cmpnd-serve returns a bare array. Any list shape is fine.
    assert isinstance(body, list)


@pytest.mark.parity
def test_list_filters_by_program_name(auth_client) -> None:
    """Filter param is accepted (status 200). Empty list when nothing matches
    is the desired shape; a 4xx would mean the param is unknown to the backend."""
    resp = auth_client.get(
        "/api/v1/modules",
        params={"program_name": "definitely_no_module_with_this_name_zzz"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
