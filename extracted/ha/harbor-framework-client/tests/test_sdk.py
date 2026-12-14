"""Behavior of the generated Fern SDK, without live API calls."""

import ast
from pathlib import Path
import re
from typing import get_args, get_origin

import httpx
import pytest
from pydantic import TypeAdapter, ValidationError

from harbor_client.base_client import (
    AsyncBaseHarborAPIClient as AsyncHarborAPIClient,
    BaseHarborAPIClient as HarborAPIClient,
)
from harbor_client.net.transport.api_error import ApiError
from harbor_client.net.transport.pagination import SyncPager, AsyncPager
from harbor_client.validation import API_VERSION
from test_contract import EMPTY_JOBS
from harbor_client.types import (
    HostedAgentConfig,
    SecretsPreflightRequestConfig,
    SubmitJobRequestConfig,
    JobPage,
    TaskVersionDetail,
    TrialDetail,
)

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT


def test_every_documented_resource_can_be_loaded_without_a_network_request():
    from harbor_client.validation import _schema

    schema = _schema()
    groups = {
        operation["operationId"].split(".", 1)[0]
        for methods in schema["paths"].values()
        for operation in methods.values()
        if isinstance(operation, dict) and "operationId" in operation
    }
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda request: pytest.fail("Resource loading sent a request")
        )
    ) as http:
        clients = [
            HarborAPIClient(harbor_api_version=API_VERSION, httpx_client=http),
            AsyncHarborAPIClient(harbor_api_version=API_VERSION, httpx_client=http),
        ]
        for group in groups:
            name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", group).lower()
            for client in clients:
                assert getattr(client, name) is getattr(client, name)


def test_generation_provenance_and_all_routes_generated():
    from harbor_client.validation import _schema

    schema = _schema()
    expected = {
        (method.upper(), path)
        for path, methods in schema["paths"].items()
        for method in methods
        if method in {"get", "post", "put", "patch", "delete", "head", "options"}
    }
    generated = set()
    for path in (PACKAGE / "src/harbor_client").glob("*/client.py"):
        for function in ast.walk(ast.parse(path.read_text())):
            if not isinstance(function, ast.FunctionDef):
                continue
            calls = [n for n in ast.walk(function) if isinstance(n, ast.Call)]
            serializers = [
                c
                for c in calls
                if isinstance(c.func, ast.Name) and c.func.id == "Serializer"
            ]
            methods = [
                c.args[0].value
                for c in calls
                if isinstance(c.func, ast.Attribute) and c.func.attr == "set_method"
            ]
            for serializer in serializers:
                route = serializer.args[0].values[-1].value
                generated.update((method, route) for method in methods)
    assert generated == expected
    assert expected


def test_sync_read_preserves_cursor_and_reuses_caller_session():
    requests = []

    def handler(request):
        requests.append(request)
        assert request.url.path == "/functions/v1/api/v1/jobs"
        assert request.headers["Harbor-API-Version"] == API_VERSION
        return httpx.Response(
            200,
            json={**EMPTY_JOBS, "next_cursor": "next/+=token"},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = HarborAPIClient(harbor_api_version=API_VERSION, httpx_client=http)
        for cursor in ["opaque/+=token", "next/+=token"]:
            pager = client.jobs.list(
                cursor=cursor,
                request_options={
                    "additional_headers": {"Authorization": "Bearer active"}
                },
            )
            assert isinstance(pager, SyncPager)
            assert next(pager.iter_pages()) == []
            page = JobPage.model_validate(pager.last_response.body)
            assert page.total == 0 and page.next_cursor == "next/+=token"
        assert not http.is_closed
    assert http.is_closed
    assert [r.url.params["cursor"] for r in requests] == [
        "opaque/+=token",
        "next/+=token",
    ]
    assert all(r.headers["authorization"] == "Bearer active" for r in requests)


def test_typed_write_resolves_protected_credentials_per_request():
    requests = []
    token = ["first"]

    def handler(request):
        requests.append(request)
        assert request.url.path.endswith("/v1/api-keys/key/revoke")
        assert not request.content
        return httpx.Response(200, json=True)

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = HarborAPIClient(
            harbor_api_version=API_VERSION, token=lambda: token[0], httpx_client=http
        )
        assert client.api_keys.revoke(key_id="key") is True
        token[0] = "refreshed"
        assert client.api_keys.revoke(key_id="key") is True
    assert [r.headers["authorization"] for r in requests] == [
        "Bearer first",
        "Bearer refreshed",
    ]


async def test_async_resource_wrapper_and_borrowed_pool():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json=EMPTY_JOBS,
        )

    # Fern's async resource methods dispatch sync transport work to worker
    # threads. A borrowed sync HTTPX pool works with both generated clients.
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = AsyncHarborAPIClient(harbor_api_version=API_VERSION, httpx_client=http)
        for _ in range(2):
            pager = client.jobs.list()
            assert isinstance(pager, AsyncPager)
            assert await anext(pager.iter_pages()) == []
        assert not http.is_closed
    assert http.is_closed and len(requests) == 2


@pytest.mark.parametrize(
    "payload",
    [
        {key: value for key, value in EMPTY_JOBS.items() if key != "total"},
        {**EMPTY_JOBS, "total": "invalid"},
    ],
)
def test_invalid_success_response_is_rejected(payload):
    with httpx.Client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    ) as http:
        client = HarborAPIClient(harbor_api_version=API_VERSION, httpx_client=http)
        with pytest.raises(ValidationError):
            list(client.jobs.list())


@pytest.mark.parametrize(
    "write,expected",
    [(False, 3), (True, 1)],
)
def test_only_reads_should_retry(write, expected):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(503, json={})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = HarborAPIClient(
            harbor_api_version=API_VERSION,
            token="test",
            httpx_client=http,
            retry={"attempts": 2, "delay_ms": 0, "jitter_ms": 0},
        )
        with pytest.raises(ApiError):
            if write:
                client.api_keys.revoke(key_id="key")
            else:
                list(client.jobs.list())
    assert len(requests) == expected


@pytest.mark.parametrize(
    "operation,status,max_retries,expected_waits",
    [
        ("trial", 503, 2, [2, 2]),
        ("prepare", 503, 2, [2, 2]),
        ("complete", 503, 2, [2, 2]),
        ("prepare", 500, 2, []),
        ("complete", 503, 0, []),
    ],
)
def test_capacity_retries_honor_retry_after_and_replay_the_same_request(
    monkeypatch, operation, status, max_retries, expected_waits
):
    requests = []
    waits = []
    resource_id = "11111111-1111-4111-8111-111111111111"

    def handler(request):
        requests.append((request.method, request.url.path, request.content))
        return httpx.Response(status, headers={"Retry-After": "2"}, json={})

    monkeypatch.setattr(
        "harbor_client.net.request_chain.handlers.retry_handler.sleep", waits.append
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = HarborAPIClient(
            harbor_api_version=API_VERSION, token="test", httpx_client=http
        )
        options = {"max_retries": max_retries}
        with pytest.raises(ApiError) as error:
            if operation == "trial":
                client.trials.get(trial_id=resource_id, request_options=options)
            elif operation == "prepare":
                client.storage.create_upload(
                    request={
                        "kind": "dataset",
                        "request_id": resource_id,
                        "organization_id": resource_id,
                        "name": "fixture",
                        "files": [],
                        "metadata": {"tasks": []},
                    },
                    request_options=options,
                )
            else:
                client.storage.complete_upload(
                    upload_id=resource_id, request_options=options
                )

    assert error.value.status_code == status
    assert waits == expected_waits
    assert requests[1:] == [requests[0]] * len(expected_waits)


def test_post_retries_can_be_disabled_per_request():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(503, json={})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = HarborAPIClient(
            harbor_api_version=API_VERSION, token="test", httpx_client=http
        )
        with pytest.raises(ApiError):
            client.api_keys.revoke(key_id="key", request_options={"max_retries": 0})
    assert len(requests) == 1


def test_required_nullable_and_optional_fields_now_stay_distinct():
    description = TaskVersionDetail.model_fields["description"]
    assert description.is_required()
    assert TypeAdapter(description.annotation).validate_python(None) is None
    assert TypeAdapter(description.annotation).validate_python("") == ""
    assert not TaskVersionDetail.model_fields["required_env"].is_required()
    assert not HostedAgentConfig.model_fields["name"].is_required()


@pytest.mark.parametrize(
    "config",
    [
        SubmitJobRequestConfig,
        SecretsPreflightRequestConfig,
    ],
)
def test_hosted_configs_reuse_the_named_agent_schema(config):
    annotation = config.model_fields["agents"].annotation
    assert get_origin(annotation) is list
    assert get_args(annotation) == (HostedAgentConfig,)


@pytest.mark.parametrize(
    "config",
    [
        SubmitJobRequestConfig,
        SecretsPreflightRequestConfig,
    ],
)
@pytest.mark.parametrize("field", ["secret_bindings", "secret_tags"])
@pytest.mark.parametrize("value", [None, [], "value"])
def test_forbidden_properties_should_be_rejected(config, field, value):
    mode = "direct" if "Direct" in config.__name__ else "gateway"
    config.model_validate({"agents": [{"name": "oracle"}], "credential_mode": mode})
    with pytest.raises(ValidationError):
        config.model_validate(
            {"agents": [{"name": "oracle", field: value}], "credential_mode": mode}
        )


@pytest.mark.parametrize("name", ["result", "storage_error"])
def test_nullable_detail_data_accepts_objects_and_rejects_primitives(name):
    field = TrialDetail.model_fields[name]
    adapter = TypeAdapter(field.annotation)
    assert field.is_required()
    assert adapter.validate_python(None) is None
    assert adapter.validate_python({"metadata": {"future": True}}) == {
        "metadata": {"future": True}
    }
    for value in ["invalid", 1, False, []]:
        with pytest.raises(ValidationError):
            adapter.validate_python(value)


def test_token_should_reach_identity_dependent_public_reads():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json=EMPTY_JOBS,
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client = HarborAPIClient(
            harbor_api_version=API_VERSION, token="test", httpx_client=http
        )
        list(client.jobs.list())
    assert requests[0].headers.get("authorization") == "Bearer test"


def test_runtime_version_matches_distribution_metadata():
    from importlib.metadata import version
    import harbor_client

    assert harbor_client.__version__ == version("harbor-framework-client")
