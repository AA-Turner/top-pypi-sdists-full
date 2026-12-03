"""Exact wire-contract enforcement around unmodified generated Fern operations."""

import asyncio
import json
import re
from pathlib import Path
from threading import Event

import httpx
import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError as ModelValidationError

from harbor_client.net.transport.api_error import ApiError
from harbor_client.validation import (
    _schema,
    ContractError,
    ContractTransport,
    async_client,
    sync_client,
)

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[1]

SPEC = _schema()
UUID = "00000000-0000-4000-8000-000000000001"
BASE = "https://api.harborframework.com/functions/v1/api"


def flatten(schema):
    """Inline $ref and fold allOf, so each API version's composition reads as one schema."""
    while "$ref" in schema:
        siblings = {key: value for key, value in schema.items() if key != "$ref"}
        target = SPEC["components"]["schemas"][schema["$ref"].split("/")[-1]]
        schema = {**target, **siblings}
    merged = {key: value for key, value in schema.items() if key != "allOf"}
    for part in map(flatten, schema.get("allOf", [])):
        for key, value in part.items():
            if key == "properties":
                properties = dict(merged.get("properties", {}))
                for name, subschema in value.items():
                    properties[name] = (
                        {"allOf": [properties[name], subschema]}
                        if name in properties
                        else subschema
                    )
                merged["properties"] = properties
            elif key == "required":
                merged["required"] = list(
                    dict.fromkeys([*merged.get("required", []), *value])
                )
            elif key == "dependentRequired":
                merged["dependentRequired"] = {**merged.get(key, {}), **value}
            elif key in {"if", "then", "else"}:
                continue
            else:
                merged.setdefault(key, value)
        if "if" in part:
            merged["conditions"] = [*merged.get("conditions", []), part]
    if "if" in schema:
        merged["conditions"] = [*merged.get("conditions", []), schema]
    return merged


def satisfies(value, schema):
    return Draft202012Validator({**SPEC, **schema}).is_valid(value)


def example_string(schema):
    by_format = {
        "date-time": "2026-11-06T12:00:00Z",
        "date": "2026-11-06",
        "uuid": UUID,
        "uri": "https://example.com",
    }
    candidates = [by_format.get(schema.get("format"), "example")]
    candidates += [UUID, "2026-11-06T12:00:00Z", "a" * 64, "example", "0"]
    for candidate in candidates:
        if schema.get("minLength", 0) <= len(candidate) <= schema.get(
            "maxLength", len(candidate)
        ) and re.search(schema.get("pattern", ""), candidate):
            return candidate
    raise ValueError(f"No example string satisfies {schema}")


def example_object(schema):
    properties = schema.get("properties", {})
    required = list(schema.get("required", []))
    value = {}
    # Each pass adds the fields that dependentRequired and if/then/else now demand.
    for _ in range(len(properties) + 2):
        constraints = {}
        for name in list(value):
            required += schema.get("dependentRequired", {}).get(name, [])
        for condition in schema.get("conditions", []):
            branch = condition.get(
                "then" if satisfies(value, condition["if"]) else "else", {}
            )
            required += branch.get("required", [])
            for name, subschema in branch.get("properties", {}).items():
                constraints.setdefault(name, []).append(subschema)
        missing = [
            name
            for name in dict.fromkeys(required)
            if name not in value
            or not all(satisfies(value[name], c) for c in constraints.get(name, []))
        ]
        if not missing:
            return value
        for name in missing:
            value[name] = example(
                {"allOf": [properties.get(name, {}), *constraints.get(name, [])]}
            )
    raise ValueError(f"No example object satisfies {schema}")


def example(schema, allow_null=True):
    """Construct synthetic response fixtures, then validate them against the spec."""
    schema = flatten(schema)
    options = schema.get("anyOf") or schema.get("oneOf")
    if options:
        chosen = (
            next((s for s in options if flatten(s).get("type") == "null"), options[0])
            if allow_null
            else next(s for s in options if flatten(s).get("type") != "null")
        )
        return example(chosen)
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = (
            "null"
            if allow_null and "null" in kind
            else next(k for k in kind if k != "null")
        )
    if kind == "object" or "properties" in schema:
        return example_object(schema)
    if kind == "array":
        return [example(schema["items"]) for _ in range(schema.get("minItems", 0))]
    if kind == "string":
        return example_string(schema)
    if kind in {"integer", "number"}:
        value = max(0, schema.get("minimum", 0))
        if "exclusiveMinimum" in schema:
            value = max(value, schema["exclusiveMinimum"] + 1)
        return min(value, schema.get("maximum", value))
    if kind == "boolean":
        return False
    return None


def response_fixture(path, method="get"):
    schema = SPEC["paths"][path][method]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]
    data = example(schema, allow_null=False)
    Draft202012Validator({**SPEC, **schema}).validate(data)
    return data


# The current contract's empty job page; tests override only the fields they exercise.
EMPTY_JOBS = {**response_fixture("/v1/jobs"), "items": [], "next_cursor": None}


def submit_request(config):
    schema = SPEC["paths"]["/v1/jobs/submit"]["post"]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    payload = example(schema, allow_null=False)
    payload.update(config=config, idempotency_key="test")
    return payload


@pytest.mark.parametrize(
    "operation", ["submit", "preflight-direct", "preflight-gateway"]
)
@pytest.mark.parametrize("field", ["secret_bindings", "secret_tags"])
@pytest.mark.parametrize("value", [None, [], "sensitive-value"])
def test_checked_operations_reject_forbidden_fields_before_network(
    operation, field, value
):
    def handler(request):
        pytest.fail("Invalid input reached the HTTP transport")

    config = {"agents": [{"name": "oracle", field: value}]}
    with sync_client(token="key", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises((ContractError, ModelValidationError, TypeError)) as error:
            if operation == "submit":
                client.jobs.submit(**submit_request(config))
            else:
                config["credential_mode"] = operation.removeprefix("preflight-")
                client.secrets.preflight(config=config)
    if isinstance(error.value, TypeError):
        # Fern wraps Pydantic errors; reject unrelated signature errors.
        assert field in str(error.value)
    assert "sensitive-value" not in str(error.value)


def test_open_agent_config_stays_open_and_valid_submission_works():
    sent = []
    payload = response_fixture("/v1/jobs/submit", "post")

    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json=payload)

    with sync_client(token="key", transport=httpx.MockTransport(handler)) as client:
        client.jobs.submit(
            **submit_request(
                {"agents": [{"name": "oracle", "future_field": {"allowed": True}}]}
            )
        )
    assert sent[0]["config"]["agents"][0]["future_field"] == {"allowed": True}


@pytest.mark.parametrize("value", [0, "invalid", [], True])
def test_non_object_detail_data_is_rejected_before_generated_decoder(value):
    payload = response_fixture("/v1/trials/{trial_id}")
    payload["trial"]["result"] = value
    with sync_client(
        token="key",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=payload)
        ),
    ) as client:
        with pytest.raises(ContractError, match="response body"):
            client.trials.get(trial_id=UUID)


def test_required_nullable_response_accepts_null_and_a_real_detail():
    payload = response_fixture("/v1/trials/{trial_id}")
    assert payload["trial"]["result"] is None
    with sync_client(
        token="key",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=payload)
        ),
    ) as client:
        detail = client.trials.get(trial_id=UUID)
    assert detail.trial.result is None


def test_checked_reads_send_auth_and_preserve_empty_strings_and_opaque_cursors():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={**EMPTY_JOBS, "next_cursor": "opaque/+=token"},
        )

    with sync_client(token="key", transport=httpx.MockTransport(handler)) as client:
        pager = client.jobs.list(q="", cursor="opaque/+=token")
        assert next(pager.iter_pages()) == []
        assert pager.last_response.body["total"] == 0
    assert requests[0].headers["authorization"] == "Bearer key"
    assert requests[0].url.params["q"] == ""
    assert requests[0].url.params["cursor"] == "opaque/+=token"


@pytest.mark.parametrize("total", [True, "0"])
def test_known_response_types_are_strict_without_rejecting_future_fields(total):
    payload = {**EMPTY_JOBS, "total": total, "future_field": True}
    with sync_client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    ) as client:
        with pytest.raises(ContractError):
            list(client.jobs.list())
    payload["total"] = 0
    with sync_client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    ) as client:
        assert list(client.jobs.list()) == []


@pytest.mark.parametrize(
    "options",
    [
        {"state": "invalid"},
        {
            "request_options": {"additional_headers": {"Harbor-API-Version": "wrong"}},
        },
    ],
)
def test_invalid_query_and_header_rejected_before_network(options):
    with sync_client(
        transport=httpx.MockTransport(
            lambda request: pytest.fail("Invalid request reached network")
        )
    ) as client:
        with pytest.raises(ContractError):
            list(client.jobs.list(**options))


def test_checked_mutations_are_never_automatically_retried():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(503, json={})

    with sync_client(token="key", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ApiError):
            client.api_keys.revoke(key_id="key")
    assert len(requests) == 1


@pytest.mark.parametrize("failure", [False, True])
def test_one_pool_is_reused_and_closed_even_on_failure(failure):
    class Pool(httpx.MockTransport):
        closed = False

        def close(self):
            self.closed = True

    pool = Pool(
        lambda request: httpx.Response(
            200,
            json=EMPTY_JOBS,
        )
    )
    try:
        with sync_client(transport=pool) as client:
            list(client.jobs.list())
            list(client.jobs.list())
            if failure:
                raise RuntimeError("caller failed")
    except RuntimeError:
        if not failure:
            raise
    assert pool.closed


async def test_async_checked_client_reuses_the_same_contract_transport():
    with_requests = []

    def handler(request):
        with_requests.append(request)
        return httpx.Response(
            200,
            json=EMPTY_JOBS,
        )

    async with async_client(
        token="key", transport=httpx.MockTransport(handler)
    ) as client:
        pager = client.jobs.list()
        assert await anext(pager.iter_pages()) == []
        assert pager.last_response.body["total"] == 0
    assert with_requests[0].headers["authorization"] == "Bearer key"


async def test_cancelled_async_workflow_waits_for_inflight_request_before_closing_pool():
    started, release, closed = Event(), Event(), Event()

    def handler(request):
        started.set()
        if not release.wait(2):
            pytest.fail("Request was not released")
        assert not closed.is_set()
        return httpx.Response(
            200,
            json=EMPTY_JOBS,
        )

    class Pool(httpx.MockTransport):
        def close(self):
            closed.set()

    async def workflow():
        async with async_client(transport=Pool(handler)) as client:
            await anext(client.jobs.list().iter_pages())

    task = asyncio.create_task(workflow())
    try:
        assert await asyncio.to_thread(started.wait, 2)
        task.cancel()
        await asyncio.sleep(0)
        assert not closed.is_set()
    finally:
        release.set()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert closed.is_set()


def test_invalid_response_closes_its_body_and_rejects_content_type():
    closed = []

    class Body(httpx.SyncByteStream):
        def __iter__(self):
            yield b'{"items": []}'

        def close(self):
            closed.append(True)

    with sync_client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, headers={"content-type": "text/plain"}, stream=Body()
            )
        )
    ) as client:
        with pytest.raises(ValueError, match="content type"):
            list(client.jobs.list())
    assert closed


def test_checked_transport_rejects_undocumented_origins_and_routes():
    with httpx.Client(
        transport=ContractTransport(
            httpx.MockTransport(
                lambda request: pytest.fail("Unknown route reached network")
            )
        )
    ) as http:
        for url in ["https://other.example/v1/jobs", BASE + "/v1/unknown"]:
            with pytest.raises(ValueError):
                http.get(url)


def test_resource_path_parameters_are_validated_before_network():
    with sync_client(
        transport=httpx.MockTransport(
            lambda request: pytest.fail("Invalid path reached network")
        )
    ) as client:
        with pytest.raises(ContractError, match="path parameter"):
            client.jobs.get(job_id="invalid-uuid")


def test_static_resource_routes_take_precedence_over_identifier_templates():
    payload = response_fixture("/v1/jobs/overview")
    with sync_client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    ) as client:
        client.jobs.get_overview(job_ids=UUID)

    payload = response_fixture("/v1/organizations/by-name/{name}")
    with sync_client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    ) as client:
        client.organizations.get_by_name(name="permissions")


def test_encoded_slash_remains_one_logical_path_parameter():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json=response_fixture("/v1/packages/versions/{version_id}/files/{file}"),
        )

    with sync_client(transport=httpx.MockTransport(handler)) as client:
        client.packages.download_file(version_id=UUID, file="folder/file.txt")
    assert b"folder%2Ffile.txt" in requests[0].url.raw_path


def test_checked_client_follows_a_new_contract_version(tmp_path, monkeypatch):
    import gzip
    import importlib.resources
    import importlib.util
    import harbor_client.validation as validation

    old_version = SPEC["info"]["version"]
    new_version = "2099-01-01.preview"

    def replace_version(value):
        if isinstance(value, dict):
            return {key: replace_version(item) for key, item in value.items()}
        if isinstance(value, list):
            return [replace_version(item) for item in value]
        return new_version if value == old_version else value

    (tmp_path / "_openapi.json.gz").write_bytes(
        gzip.compress(json.dumps(replace_version(SPEC)).encode())
    )
    original_files = importlib.resources.files
    monkeypatch.setattr(
        importlib.resources,
        "files",
        lambda package: (
            tmp_path if package == "harbor_client" else original_files(package)
        ),
    )
    module_spec = importlib.util.spec_from_file_location(
        "harbor_client._future_contract_validation", validation.__file__
    )
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    # Emulate importing the public client against the replacement SDK contract.
    monkeypatch.setattr("harbor_client.client._http", module._http)
    sent = []

    def handler(request):
        sent.append(request)
        return httpx.Response(200, json=response_fixture("/v1/api-keys"))

    with module.sync_client(
        token="key", transport=httpx.MockTransport(handler)
    ) as client:
        next(client.api_keys.list().iter_pages())
    assert sent[0].headers["Harbor-API-Version"] == new_version
