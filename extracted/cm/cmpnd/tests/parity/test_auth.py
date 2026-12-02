"""cmpnd-serve auth API conformance.

Originally ported from the Rails request specs, preserved at
`rails-final:observe/spec/requests/api/v1/auth_spec.rb`.

Black-box: requires CMPND_API_KEY to be a valid key against the
cmpnd-serve backend. Tests that need to construct a *new* org/user/key
are out of scope here — that's a setup concern, not a contract concern.
The scenarios all read or mutate state that the seeded API key already
owns.
"""

from __future__ import annotations

import pytest


@pytest.mark.parity
def test_me_requires_authentication(anon_client) -> None:
    resp = anon_client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.parity
def test_me_returns_current_caller(auth_client) -> None:
    resp = auth_client.get("/api/v1/auth/me")
    assert resp.status_code == 200
    body = resp.json()
    # Wire shape: organization + api_key always present; user may be
    # null for legacy unattributed keys.
    assert "organization" in body
    assert "name" in body["organization"]
    assert "api_key" in body
    assert "name" in body["api_key"]
    assert "user" in body  # key may be null


@pytest.mark.parity
def test_list_api_keys_returns_array(auth_client) -> None:
    resp = auth_client.get("/api/v1/auth/api-keys")
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body.get("api_keys"), list)
    assert len(body["api_keys"]) >= 1
    # Every row carries a name + masked-display fields per the audit row.
    sample = body["api_keys"][0]
    assert "name" in sample
    assert "id" in sample


@pytest.mark.parity
def test_create_api_key_round_trip(auth_client) -> None:
    """Create + delete; the create response is one-time-reveal."""
    payload = {"name": "parity-test-key", "scopes": ["traces:read"]}
    create = auth_client.post("/api/v1/auth/api-keys", json=payload)
    assert create.status_code == 201, create.text
    body = create.json()
    # cmpnd-serve mints `ck_<base64url>` raw tokens (hashed via SHA-256
    # in api_keys). The `cmpnd_<hex>` prefix is accepted too for history:
    # that was the Rails token shape when this was a cross-backend suite.
    assert body["key"].startswith("cmpnd_") or body["key"].startswith("ck_")
    assert body["name"] == "parity-test-key"
    assert body["scopes"] == ["traces:read"]

    # Cleanup — and also exercises DELETE.
    revoke = auth_client.delete(f"/api/v1/auth/api-keys/{body['id']}")
    assert revoke.status_code == 204
