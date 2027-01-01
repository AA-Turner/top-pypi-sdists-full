import json

import httpx
import pytest

from healthcloud.clients.person import PersonClient
from healthcloud.models.openapi_generated.person.models.update_person_request import UpdatePersonRequest

PERSON_ID = "person-1"


def test_person_outcome_and_wrong_state():
    state = {"person_id": PERSON_ID, "first_name": "Original", "last_name": "Person"}
    attrs = {"test_key": "original", "sentinel": "keep"}

    def handle(request):
        path = request.url.path
        if request.method == "GET":
            return httpx.Response(200, json=attrs if path.endswith("attributes") else state)
        patch = json.loads(request.content)
        if path.endswith("attributes"):
            attrs.update(patch)
            return httpx.Response(200, json=attrs)
        state.update(patch)
        return httpx.Response(200, json=state)

    client = PersonClient("dev", tenant_id="tenant", access_token="synthetic")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    try:
        original, original_attr = client.get_person(PERSON_ID).first_name, client.get_attributes(PERSON_ID)["test_key"]
        client.update_person(PERSON_ID, UpdatePersonRequest(first_name="Changed"))
        client.update_attributes(PERSON_ID, {"test_key": "changed"})
        assert client.get_person(PERSON_ID).first_name == "Changed" and client.get_attributes(PERSON_ID) == {
            "test_key": "changed",
            "sentinel": "keep",
        }
        client.update_person(PERSON_ID, UpdatePersonRequest(first_name=original))
        client.update_attributes(PERSON_ID, {"test_key": original_attr})
        assert (
            client.get_person(PERSON_ID).first_name == "Original"
            and client.get_attributes(PERSON_ID)["sentinel"] == "keep"
        )
    finally:
        client.close()
        assert client._client.is_closed


def test_person_failure_releases_owned_resources():
    client = PersonClient("dev", access_token="synthetic")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(lambda _r: httpx.Response(503, json={})))
    try:
        with pytest.raises(Exception):
            client.get_person(PERSON_ID)
    finally:
        client.close()
    assert client._client.is_closed


def test_person_fixture_lifecycle_restores_before_failure():
    state = {"person_id": PERSON_ID, "first_name": "Original"}
    attrs = {"test_key": "original", "sentinel": "keep"}

    def handle(request):
        body = json.loads(request.content) if request.method == "PATCH" else {}
        if request.url.path.endswith("attributes"):
            if request.method == "GET":
                return httpx.Response(200, json=attrs)
            attrs.update(body)
            return httpx.Response(200, json=attrs)
        if request.method == "GET":
            return httpx.Response(200, json=state)
        state.update(body)
        return httpx.Response(200, json=state)

    client = PersonClient("dev", access_token="synthetic")
    client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handle))
    original = client.get_person(PERSON_ID).first_name
    try:
        client.update_person(PERSON_ID, UpdatePersonRequest(first_name="Changed"))
        client.update_attributes(PERSON_ID, {"test_key": "changed"})
        raise AssertionError("injected readback failure")
    except AssertionError:
        client.update_person(PERSON_ID, UpdatePersonRequest(first_name=original))
        client.update_attributes(PERSON_ID, {"test_key": "original"})
    finally:
        client.close()
    assert (
        state["first_name"] == "Original"
        and attrs == {"test_key": "original", "sentinel": "keep"}
        and client._client.is_closed
    )
