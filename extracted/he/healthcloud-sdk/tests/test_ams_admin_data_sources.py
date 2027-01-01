"""Offline contracts for strict AMS data-source catalog reads."""

from __future__ import annotations

import httpx
import pytest

from healthcloud import HCSDK

DATA_SOURCE = {
    "id": "source/one",
    "name": "Health Records",
    "description": "private description",
    "future_field": "ignored",
}


def _attach(client, handler):
    client._client.close()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))


def test_data_sources_resource_borrows_facade_transport_and_decodes_typed_reads():
    """Wrong routes, auth, decoding, lifecycle, or mutation methods break this test."""
    from healthcloud.clients.ams_admin_resources import DataSourcesResource
    from healthcloud.models.ams_admin import DataSource

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer private-token"
        if request.url.path.endswith("/data-sources"):
            return httpx.Response(200, json=[DATA_SOURCE])
        return httpx.Response(200, json=DATA_SOURCE)

    with HCSDK(access_token="private-token", ams_base_url_override="https://ams.example.test/api/ams") as sdk:
        client = sdk.ams_admin
        resource = client.data_sources
        assert isinstance(resource, DataSourcesResource)
        assert resource._client is client
        assert not hasattr(resource, "close")
        assert all(not hasattr(resource, name) for name in ("create", "update", "delete", "assign", "execute"))
        _attach(client, handler)

        data_sources = resource.list()
        data_source = resource.get("source/one")

        assert all(isinstance(item, DataSource) for item in data_sources)
        assert data_source.description == "private description"
        assert not hasattr(data_source, "future_field")

    assert calls == [
        "https://ams.example.test/api/ams/data-sources",
        "https://ams.example.test/api/ams/data-sources/source%2Fone",
    ]


@pytest.mark.parametrize("identifier", ["", "   ", ".", "..", 1, b"source"])
def test_data_source_get_refuses_unsafe_ids_before_transport(identifier: object):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda request: pytest.fail(f"unsafe ID reached transport: {request.url}"))
        with pytest.raises(ValueError):
            sdk.ams_admin.data_sources.get(identifier)


@pytest.mark.parametrize(
    "body",
    [
        {},
        ["not-an-object"],
        [DATA_SOURCE | {"id": ""}],
        [DATA_SOURCE | {"id": "   "}],
        [DATA_SOURCE | {"id": "."}],
        [DATA_SOURCE | {"id": ".."}],
        [DATA_SOURCE | {"id": 7}],
        [DATA_SOURCE | {"name": None}],
        [{key: value for key, value in DATA_SOURCE.items() if key != "description"}],
    ],
)
def test_data_source_list_refuses_malformed_response_shapes(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.data_sources.list()


@pytest.mark.parametrize("body", [[], "source", DATA_SOURCE | {"description": 7}])
def test_data_source_get_refuses_non_object_or_malformed_response(body):
    with HCSDK(access_token="private-token") as sdk:
        _attach(sdk.ams_admin, lambda _request: httpx.Response(200, json=body))
        with pytest.raises((TypeError, ValueError)):
            sdk.ams_admin.data_sources.get("source")
