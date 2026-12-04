"""Multi-media PATCH support in the generated Python client."""

from agilicus.agilicus_api.api_client import ApiClient
from agilicus.agilicus_api.api_client import Endpoint

JSON_PATCH = "application/json-patch+json"
MERGE_PATCH = "application/merge-patch+json"


class _FirstMediaTypeOnly:
    """Stands in for the single schema the generator would pick."""


def _api_client():
    api_client = ApiClient()
    captured = {}

    def fake_call_api(*args, **kwargs):
        captured["path"] = args[0]
        captured["method"] = args[1]
        captured["header_params"] = dict(args[4])
        captured["body"] = kwargs.get("body")
        return None

    api_client.call_api = fake_call_api
    return api_client, captured


def _endpoint(api_client):
    return Endpoint(
        settings={
            "response_type": None,
            "auth": [],
            "endpoint_path": "/v2/things/{thing_id}",
            "operation_id": "patch_thing",
            "http_method": "PATCH",
            "servers": None,
        },
        params_map={
            "all": ["body"],
            "required": ["body"],
            "nullable": [],
            "enum": [],
            "validation": [],
        },
        root_map={
            "validations": {},
            "allowed_values": {},
            "openapi_types": {"body": (_FirstMediaTypeOnly,)},
            "attribute_map": {"body": "body"},
            "location_map": {"body": "body"},
            "collection_format_map": {},
        },
        headers_map={
            "accept": ["application/json"],
            "content_type": [JSON_PATCH, MERGE_PATCH],
        },
        api_client=api_client,
        callable=lambda *args, **kwargs: None,
    )


def _patch(endpoint, body, headers=None):
    kwargs = {
        "body": body,
        "async_req": False,
        "_return_http_data_only": True,
        "_preload_content": True,
        "_request_timeout": None,
        "_check_input_type": True,
        "_check_return_type": True,
        "_host_index": None,
    }
    if headers is not None:
        kwargs["_headers"] = headers
    endpoint.call_with_http_info(**kwargs)


def test_multi_media_body_accepts_either_shape():
    api_client, captured = _api_client()
    endpoint = _endpoint(api_client)
    # Keep the first media type's model as well as the two raw shapes.
    assert endpoint.openapi_types["body"] == (dict, list, _FirstMediaTypeOnly)

    _patch(endpoint, {"description": "merge"})
    assert captured["body"] == {"description": "merge"}

    _patch(endpoint, [{"op": "replace", "path": "/description", "value": "x"}])
    assert captured["body"] == [{"op": "replace", "path": "/description", "value": "x"}]


def test_multi_media_body_still_accepts_the_first_media_type_model():
    # Callers of the deprecated generic method may keep passing the model it
    # was generated with; widening the type must not remove that option.
    api_client, captured = _api_client()
    body = _FirstMediaTypeOnly()
    _patch(_endpoint(api_client), body)
    assert captured["body"] is body


def test_default_content_type_is_the_first_media_type():
    api_client, captured = _api_client()
    _patch(_endpoint(api_client), {"description": "merge"})
    assert captured["header_params"]["Content-Type"] == JSON_PATCH


def test_caller_content_type_is_sent_unchanged():
    api_client, captured = _api_client()
    _patch(
        _endpoint(api_client),
        {"description": "merge"},
        headers={"Content-Type": MERGE_PATCH},
    )
    assert captured["header_params"]["Content-Type"] == MERGE_PATCH


def test_content_type_matching_is_case_insensitive():
    api_client, captured = _api_client()
    _patch(
        _endpoint(api_client),
        {"description": "merge"},
        headers={"content-type": MERGE_PATCH},
    )
    content_types = [
        name for name in captured["header_params"] if name.lower() == "content-type"
    ]
    assert content_types == ["content-type"]
    assert captured["header_params"]["content-type"] == MERGE_PATCH


def test_default_header_does_not_override_the_caller():
    api_client, captured = _api_client()
    api_client.set_default_header("Content-Type", "application/json")
    _patch(
        _endpoint(api_client),
        {"description": "merge"},
        headers={"Content-Type": MERGE_PATCH},
    )
    content_types = [
        name for name in captured["header_params"] if name.lower() == "content-type"
    ]
    assert content_types == ["Content-Type"]
    assert captured["header_params"]["Content-Type"] == MERGE_PATCH
