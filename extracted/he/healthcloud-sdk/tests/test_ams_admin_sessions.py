"""Offline contracts for typed governed authoring sessions and messages."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK
from healthcloud.errors import HealthCloudHTTPError


def _session(**changes):
    return {
        "id": "session/one",
        "tenant_id": "tenant",
        "user_id": "private-user",
        "agent_id": "agent-one",
        "operation": "modify",
        "mode": "plan",
        "status": "active",
        "initial_prompt": "private initial prompt",
        "created_at": "2026-10-30T09:00:00Z",
        "updated_at": "2026-10-30T09:05:00Z",
        "expires_at": None,
        "future_field": "ignored",
    } | changes


def _message(**changes):
    return {
        "id": "message/one",
        "tenant_id": "tenant",
        "session_id": "session/one",
        "user_id": "private-user",
        "role": "user",
        "content": "private message content",
        "mode": "plan",
        "attachment_ids": [],
        "plan_id": None,
        "model": None,
        "idempotency_key": None,
        "created_at": "2026-10-30T09:01:00Z",
        "updated_at": "2026-10-30T09:01:00Z",
        "future_field": "ignored",
    } | changes


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_sessions_resource_borrows_transport_and_decodes_exact_routes():
    """Wrong routes, verbs, bodies, or decoding break this test."""
    from healthcloud.clients.ams_admin_resources import MessagesResource, SessionsResource
    from healthcloud.models.ams_tuning import TuningMessage, TuningSession

    calls: list[tuple[str, str, object, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(
            (request.method, request.url.raw_path.decode().split("?")[0], request.url.query, request.content or None)
        )
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/vibecoder/sessions") and request.method == "POST":
            return httpx.Response(201, json=_session())
        if request.url.path.endswith("/vibecoder/sessions"):
            return httpx.Response(200, json=[_session(), _session(id="session-two", agent_id=None)])
        if request.url.path.endswith("/messages") and request.method == "POST":
            return httpx.Response(201, json=_message())
        if request.url.path.endswith("/messages"):
            return httpx.Response(200, json=[_message()])
        return httpx.Response(200, json=_session())

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.sessions
        assert isinstance(resource, SessionsResource)
        assert isinstance(resource.messages, MessagesResource)
        assert resource._client is client
        assert resource.messages._client is client
        assert not hasattr(resource, "close")
        assert not hasattr(resource.messages, "close")
        assert all(not hasattr(resource, name) for name in ("update", "delete", "apply", "rollback"))
        _attach(client, handler)

        created = resource.create(agent_id="agent-one", initial_prompt="private initial prompt")
        listed = resource.list(limit=25)
        fetched = resource.get("session/one")
        messages = resource.messages.list("session/one", limit=5)
        added = resource.messages.add("session/one", content="private new content", idempotency_key="key-one")

    assert isinstance(created, TuningSession)
    assert created.initial_prompt == "private initial prompt"
    assert created.mode == "plan"
    assert not hasattr(created, "future_field")
    assert [item.id for item in listed] == ["session/one", "session-two"]
    assert fetched.id == "session/one"
    assert isinstance(messages[0], TuningMessage)
    assert messages[0].content == "private message content"
    assert isinstance(added, TuningMessage)
    assert not hasattr(added, "future_field")

    import json

    def body(value: dict) -> bytes:
        return json.dumps(value, separators=(",", ":")).encode()

    assert calls == [
        (
            "POST",
            "/api/ams/vibecoder/sessions",
            b"",
            body({"mode": "plan", "agent_id": "agent-one", "initial_prompt": "private initial prompt"}),
        ),
        ("GET", "/api/ams/vibecoder/sessions", b"limit=25", None),
        ("GET", "/api/ams/vibecoder/sessions/session%2Fone", b"", None),
        ("GET", "/api/ams/vibecoder/sessions/session%2Fone/messages", b"limit=5", None),
        (
            "POST",
            "/api/ams/vibecoder/sessions/session%2Fone/messages",
            b"",
            body({"content": "private new content", "mode": "plan", "idempotency_key": "key-one"}),
        ),
    ]


def test_session_create_omits_unset_optional_fields():
    """A create body carries only the mode when nothing optional is set (no agent, no prompt)."""
    import json

    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(201, json=_session(agent_id=None, initial_prompt=None))

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.sessions.create()

    assert bodies == [{"mode": "plan"}]


def test_message_replay_returns_the_existing_message_without_a_second_write():
    """An idempotency replay answers 201 with the existing message; the SDK reports it as-is."""
    posts = 0
    existing = _message(id="message-one", idempotency_key="key-one")

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal posts
        assert request.method == "POST"
        posts += 1
        return httpx.Response(201, json=existing)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        first = sdk.ams_admin.sessions.messages.add("session/one", content="content", idempotency_key="key-one")
        second = sdk.ams_admin.sessions.messages.add("session/one", content="content", idempotency_key="key-one")

    assert posts == 2
    assert first.id == second.id == "message-one"


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_session_identifiers_are_refused_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.get(identifier)
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.messages.list(identifier)
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.messages.add(identifier, content="content")


@pytest.mark.parametrize("limit", [0, -1, 101, True])
def test_session_list_refuses_limits_the_server_would_clamp(limit):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid limit reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.list(limit=limit)


@pytest.mark.parametrize("limit", [0, 201, True])
def test_message_list_refuses_limits_the_server_would_clamp(limit):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid limit reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.messages.list("session", limit=limit)


@pytest.mark.parametrize(
    "arguments",
    [
        {"content": ""},
        {"content": "x" * 20001},
        {"content": "content", "mode": "apply"},
        {"content": "content", "idempotency_key": "k" * 129},
    ],
)
def test_message_add_refuses_invalid_payloads_before_transport(arguments):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid payload reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.messages.add("session", **arguments)


def test_session_create_refuses_invalid_payloads_before_transport():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid payload reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.create(mode="apply")
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.create(initial_prompt="x" * 20001)
        with pytest.raises(ValueError):
            sdk.ams_admin.sessions.create(agent_id=5)


def test_contract_legal_blank_and_whitespace_values_are_sent_not_invented_against():
    """#837 item 5: the client refuses only what the published contract refuses.

    ``agent_id`` and ``initial_prompt`` declare no minimum length and no
    ``maxLength`` on ``agent_id``; ``content`` declares ``minLength: 1`` only.
    A blank or whitespace value therefore belongs to the server's own rules,
    and an arbitrarily long ``agent_id`` is not the client's to reject.
    """
    import json

    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        if request.url.path.endswith("/messages"):
            return httpx.Response(201, json=_message(content=bodies[-1]["content"]))
        return httpx.Response(201, json=_session())

    long_agent_id = "a" * 400
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.sessions.create(agent_id=long_agent_id, initial_prompt="")
        sdk.ams_admin.sessions.create(agent_id="   ", initial_prompt="   ")
        sdk.ams_admin.sessions.messages.add("session", content="\n", idempotency_key="")

    assert bodies[0] == {"mode": "plan", "agent_id": long_agent_id, "initial_prompt": ""}
    assert bodies[1] == {"mode": "plan", "agent_id": "   ", "initial_prompt": "   "}
    assert bodies[2] == {"content": "\n", "mode": "plan", "idempotency_key": ""}


@pytest.mark.parametrize(
    ("method", "body"),
    [
        ("get", "not-an-object"),
        ("get", ["session"]),
        ("create", "not-an-object"),
        ("create", None),
        ("create", 7),
        ("add", "not-an-object"),
        ("add", None),
        ("add", ["message"]),
    ],
)
def test_non_object_2xx_bodies_are_refused_as_shape_violations(method, body):
    """#837 item 2: a 2xx body that is not an object is a validation refusal.

    The shared typed decoder rejects a wrong-shaped response before a caller
    can mistake it for a decoded session or message and dereference its fields.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200 if method == "get" else 201, json=body)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        with pytest.raises(ValueError) as raised:
            if method == "get":
                sdk.ams_admin.sessions.get("session")
            elif method == "create":
                sdk.ams_admin.sessions.create()
            else:
                sdk.ams_admin.sessions.messages.add("session", content="content")
    assert "expected a" in str(raised.value)


def test_protected_free_text_is_absent_from_the_model_repr():
    """#837 item 4: no repr, log line or traceback can emit protected text."""

    from healthcloud.models.ams_tuning import TuningMessage, TuningSession

    session = TuningSession.from_dict(_session())
    message = TuningMessage.from_dict(_message())

    assert "private initial prompt" not in repr(session)
    assert "private message content" not in repr(message)
    assert message.content == "private message content"
    assert session.initial_prompt == "private initial prompt"


def test_session_http_errors_surface_with_status_for_the_cli():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(409, json={"detail": "message mode must match session mode"})

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        with pytest.raises(HealthCloudHTTPError) as raised:
            sdk.ams_admin.sessions.messages.add("session", content="content", mode="implement")
    assert raised.value.status_code == 409


def test_tuning_contract_is_unchanged_by_the_new_resource():
    """The retained tuning helpers keep their signatures and call shapes (#982 story 4)."""
    import inspect

    from healthcloud.clients.ams_admin import AmsAdminClient

    assert (
        str(inspect.signature(AmsAdminClient.create_tuning_session))
        == "(self, agent_id: str) -> healthcloud.models.ams_tuning.TuningSession"
    )
    assert list(inspect.signature(AmsAdminClient.generate_tuning_plan).parameters) == [
        "self",
        "session_id",
        "prompt",
        "idempotency_key",
        "exact_changes",
    ]
    assert list(inspect.signature(AmsAdminClient.apply_tuning_plan).parameters) == [
        "self",
        "plan_id",
        "plan_hash",
        "expected_config_version",
        "confirm",
    ]
    assert list(inspect.signature(AmsAdminClient.rollback_tuning_plan).parameters) == [
        "self",
        "plan_id",
        "expected_config_version",
        "confirm",
        "reason",
    ]
