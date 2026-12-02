"""Unit tests for ``tests.e2e.helpers.seal_lm_credential``.

The stress lanes seal each run's provider key through ``POST /api/v1/org/credentials``
and make it the org's default before they deploy, because a deploy seals nothing and a
call that names no credential spends the default. These tests check the requests the
helper sends against a local server, so a body that a serve release would refuse fails
here rather than ten minutes into a release lane.

The body is the one every serve release in production accepts: ``target``,
``api_base`` and ``api_key``. Serve's decoder refuses unknown fields, so a field that
only a newer serve reads would fail the lane against an older one.
"""

from __future__ import annotations

import uuid

import pytest

from tests._credential_route import credential_route
from tests.e2e.helpers import seal_lm_credential


@pytest.fixture
def key() -> str:
    """A provider key no other test uses. The helper seals each credential once per
    process, and a loopback port can come round again, so a shared key could make a
    later test see no request at all."""
    return f"provider-key-{uuid.uuid4().hex}"


def test_seals_under_the_models_provider_at_the_given_base(key):
    with credential_route() as route:
        target = seal_lm_credential(
            endpoint=route.endpoint,
            platform_key="platform-key",
            model="bedrock/us.amazon.nova-micro-v1:0",
            api_key=key,
            api_base="https://bedrock-runtime.us-east-1.amazonaws.com",
        )

    assert target == "bedrock"
    seal, default = route.requests
    assert (seal.method, seal.path, seal.api_key) == ("POST", "/api/v1/org/credentials", "platform-key")
    assert seal.body == {
        "target": "bedrock",
        "api_base": "https://bedrock-runtime.us-east-1.amazonaws.com",
        "api_key": key,
    }
    assert (default.method, default.path, default.api_key) == (
        "PUT",
        "/api/v1/org/credentials/default",
        "platform-key",
    )
    assert default.body == {"name": "bedrock"}


def test_omits_the_base_when_none_is_given(key):
    """Serve fills an omitted base from the target. An empty string is not omitted: serve
    refuses it as a malformed URL."""
    with credential_route() as route:
        seal_lm_credential(endpoint=route.endpoint, platform_key="p", model="openai/gpt-4o", api_key=key, api_base=None)

    seal, _ = route.requests
    assert seal.body == {"target": "openai", "api_key": key}


def test_seals_each_credential_once_per_process(key):
    """A deploy used to seal on every call. One seal per run covers every deploy in it,
    because the key and the base stay the same for the whole run."""
    with credential_route() as route:
        for _ in range(3):
            seal_lm_credential(endpoint=route.endpoint, platform_key="p", model="bedrock/a", api_key=key, api_base=None)
        seal_lm_credential(endpoint=route.endpoint, platform_key="p", model="bedrock/b", api_key=key, api_base=None)
        seal_lm_credential(
            endpoint=route.endpoint, platform_key="p", model="bedrock/a", api_key=key + "-rotated", api_base=None
        )

    assert [r.body["api_key"] for r in route.requests if r.method == "POST"] == [key, key + "-rotated"]


def test_a_refusal_names_the_target_and_the_status_and_never_the_key(key):
    with credential_route(status=403, answer={"error": "organization owner only"}) as route:
        with pytest.raises(RuntimeError) as raised:
            seal_lm_credential(endpoint=route.endpoint, platform_key="p", model="bedrock/x", api_key=key, api_base=None)

    message = str(raised.value)
    assert "bedrock" in message
    assert "403" in message
    assert "organization owner only" in message
    assert key not in message


def test_a_refused_seal_is_retried_on_the_next_call(key):
    with credential_route(status=502) as route:
        for _ in range(2):
            with pytest.raises(RuntimeError):
                seal_lm_credential(
                    endpoint=route.endpoint, platform_key="p", model="bedrock/x", api_key=key, api_base=None
                )

    assert [r.method for r in route.requests] == ["POST", "POST"]


def test_a_model_that_names_no_provider_is_refused_before_any_request(key):
    with credential_route() as route:
        with pytest.raises(ValueError, match="names no provider"):
            seal_lm_credential(endpoint=route.endpoint, platform_key="p", model="gpt-4o", api_key=key, api_base=None)

    assert route.requests == []


def test_a_serve_with_no_credential_service_has_nothing_to_seal(key):
    """Serve answers 503 when no credential service is configured, as `just serve
    dev-wasm` runs. Such a serve spends its own operator key and holds no org
    credential, so the stress suite against it seals nothing and goes on."""
    with credential_route(status=503, answer={"error": "no credential service is configured"}) as route:
        target = seal_lm_credential(
            endpoint=route.endpoint, platform_key="p", model="fireworks_ai/x", api_key=key, api_base=None
        )

    assert target == "fireworks_ai"
    assert [r.method for r in route.requests] == ["POST"]


@pytest.mark.parametrize(
    ("status", "answer"),
    [(404, "404 page not found\n"), (405, "Method Not Allowed\n")],
    ids=["no-such-route", "method-not-allowed"],
)
def test_a_serve_that_predates_defaults_has_no_default_to_set(key, status, answer):
    """A serve that predates defaults resolves a credential by the model's prefix, so its
    mux's own refusal of the default route is not a failure."""
    with credential_route(default_status=status, default_answer=answer) as route:
        target = seal_lm_credential(
            endpoint=route.endpoint, platform_key="p", model="bedrock/x", api_key=key, api_base=None
        )

    assert target == "bedrock"
    assert [r.method for r in route.requests] == ["POST", "PUT"]


def test_a_refused_default_raises_with_serves_reason(key):
    """A serve with the route answers JSON. Its 404 says the org holds no credential under
    the name, which no retry of the deploy fixes, so the helper stops here."""
    with credential_route(
        default_status=404, default_answer='{"error":"no live LM credential named bedrock"}'
    ) as route:
        with pytest.raises(RuntimeError, match="no live LM credential named bedrock"):
            seal_lm_credential(endpoint=route.endpoint, platform_key="p", model="bedrock/x", api_key=key, api_base=None)

    # The seal is tried again on the next call, since the default never took.
    assert [r.method for r in route.requests] == ["POST", "PUT"]
