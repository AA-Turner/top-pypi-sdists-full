"""Offline contracts for strict AMS skill catalog reads."""

from __future__ import annotations

import json

import httpx
import pytest

from healthcloud import HCSDK

SKILL = {
    "id": "skill/one",
    "tenant_id": "tenant",
    "created_by_user_id": "creator-private",
    "created_at": "2026-10-29T12:00:00Z",
    "updated_at": "2026-10-29T13:00:00Z",
    "created_date": "2026-10-29",
    "name": "Schedule Lookup",
    "description": "private description",
    "tool_ids": ["tool-two", "tool-one"],
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_skills_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, decoding, lifecycle, or mutation methods break this test."""
    from healthcloud.clients.ams_admin_resources import SkillsResource
    from healthcloud.models.ams_admin import Skill

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/skills"):
            return httpx.Response(200, json=[SKILL, SKILL | {"id": "skill-two"}])
        return httpx.Response(200, json=SKILL)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.skills
        assert isinstance(resource, SkillsResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert not hasattr(resource, "assign")
        _attach(client, handler)

        skills = resource.list()
        skill = resource.get("skill/one")

        assert all(isinstance(item, Skill) for item in skills)
        assert skill.tool_ids == ["tool-two", "tool-one"]
        assert skill.created_by_user_id == "creator-private"
        assert skill.model_dump()["name"] == "Schedule Lookup"
        assert not hasattr(skill, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/skills",
        "https://ams.example.test/api/ams/skills/skill%2Fone",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_skill_get_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.skills.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [SKILL | {"id": ""}],
        [SKILL | {"tenant_id": " "}],
        [SKILL | {"created_by_user_id": 7}],
        [SKILL | {"name": ""}],
        [SKILL | {"tool_ids": "tool-one"}],
        [SKILL | {"tool_ids": [""]}],
        [SKILL | {"tool_ids": [7]}],
    ],
)
def test_skill_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.skills.list()


@pytest.mark.parametrize(
    "body",
    [
        [],
        "skill",
        SKILL | {"tenant_id": 7},
        SKILL | {"created_at": " "},
        SKILL | {"updated_at": ""},
        SKILL | {"created_date": " "},
        SKILL | {"tool_ids": None},
    ],
)
def test_skill_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.skills.get("skill")


# --- Send-once skill writes (#822) ---


def test_skills_create_posts_required_fields_and_decodes_201():
    from healthcloud.models.ams_admin import Skill

    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(201, json=SKILL)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        skill = sdk.ams_admin.skills.create(
            name="Schedule Lookup",
            created_by_user_id="creator-private",
            description="description",
            tool_ids=["tool-two", "tool-one"],
        )

    assert isinstance(skill, Skill)
    assert calls == [
        (
            "POST",
            "/api/ams/skills",
            {
                "name": "Schedule Lookup",
                "created_by_user_id": "creator-private",
                "description": "description",
                "tool_ids": ["tool-two", "tool-one"],
            },
        )
    ]


def test_skills_create_omits_unset_optional_fields():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(201, json=SKILL)

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, handler)
        sdk.ams_admin.skills.create(name="Ops", created_by_user_id="creator-private")

    assert calls == [{"name": "Ops", "created_by_user_id": "creator-private"}]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "", "created_by_user_id": "u"},
        {"name": "n", "created_by_user_id": " "},
        {"name": "n", "created_by_user_id": "u", "description": ""},
        {"name": "n", "created_by_user_id": "u", "tool_ids": [""]},
        {"name": "n", "created_by_user_id": "u", "tool_ids": "tool"},
    ],
)
def test_skills_create_refuses_invalid_input_before_transport(kwargs):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"invalid input reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.skills.create(**kwargs)


def test_skills_update_sends_only_set_fields():
    calls: list[tuple[str, str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url), json.loads(request.content)))
        return httpx.Response(200, json=SKILL)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        skill = sdk.ams_admin.skills.update("skill/one", name="Renamed", description=None, tool_ids=[])

    from healthcloud.models.ams_admin import Skill

    assert isinstance(skill, Skill) and skill.id == "skill/one"
    assert calls == [
        (
            "PUT",
            "https://ams.example.test/api/ams/skills/skill%2Fone",
            {"name": "Renamed", "description": None, "tool_ids": []},
        )
    ]


def test_skills_update_requires_at_least_one_field():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"empty update reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.skills.update("skill")


@pytest.mark.parametrize("identifier", ["", "   ", ".", ".."])
def test_skill_write_refuses_unsafe_ids_before_transport(identifier: str):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        for call in (
            lambda: sdk.ams_admin.skills.update(identifier, name="x"),
            lambda: sdk.ams_admin.skills.delete(identifier),
        ):
            with pytest.raises(ValueError):
                call()


def test_skills_delete_round_trip_and_refuses_unexpected_content():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        return httpx.Response(204)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        _attach(sdk.ams_admin, handler)
        assert sdk.ams_admin.skills.delete("skill") is None

    assert calls == [("DELETE", "/api/ams/skills/skill")]

    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=SKILL))
        with pytest.raises(ValueError):
            sdk.ams_admin.skills.delete("skill")


def test_skills_write_refuses_non_object_response():
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(201, json=[SKILL]))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.skills.create(name="Ops", created_by_user_id="u")
