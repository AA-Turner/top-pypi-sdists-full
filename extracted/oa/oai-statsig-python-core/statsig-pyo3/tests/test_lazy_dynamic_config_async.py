import asyncio
import hashlib
import json
import threading
import subprocess
import sys
import time

import pytest
from google.protobuf.json_format import MessageToDict
from google.protobuf.struct_pb2 import Struct
from google.protobuf.wrappers_pb2 import Int64Value
from packaged_config_fixture import packaged_config
from werkzeug import Response
from mock_scrapi import MockScrapi
from statsig_python_core import (
    DynamicConfigEvaluationOptions,
    EvaluationCache,
    Statsig,
    StatsigOptions,
    StatsigUser,
    TypedConfigConversionError,
    TypedConfigUnavailableError,
)

NAME = "lazy_config"
VALUE = {"answer": "loaded", "nested": {"enabled": True, "items": [1, 2]}}
BODY = json.dumps(VALUE, separators=(",", ":")).encode()
SHA = hashlib.sha256(BODY).hexdigest()
BLOB_PATH = f"/v1/dynamic_config_value/{SHA}"


def _config():
    return {
        "type": "dynamic_config", "entity": "dynamic_config", "enabled": True,
        "salt": "salt", "idType": "userID", "version": 1, "checksum": "1",
        "loadMode": "lazy", "defaultValue": {"value": BLOB_PATH}, "rules": [],
        "remoteConfigMetadata": {
            "sha256": SHA, "byteLength": len(BODY),
            "contentType": "application/json", "compression": "none",
        },
    }


@pytest.fixture
def setup_sdk(httpserver):
    instances = []
    pending = []

    def setup(enabled=True, corrupt=False, cache=None, delayed=None, logging=True, delay_s=0, sdk_threads=None, projection=False, configs=None, **extra_options):
        scrapi = MockScrapi(httpserver)
        scrapi.stub("/v2/download_config_specs", json.dumps({
            "dynamic_configs": configs if configs is not None else {NAME: _config()}, "feature_gates": {}, "layer_configs": {},
            "condition_map": {}, "experiment_to_layer": {}, "has_updates": True,
            "time": 1, "checksum": "snapshot-1", "response_format": "dcs-v2",
            "company_id": "lazy-python-test",
        }))
        if delayed is not None:
            pending.append(delayed[1])

        def respond(request):
            with scrapi.lock:
                scrapi.requests.append(request)
            if delayed is not None:
                started, release = delayed
                started.set()
                release.wait(5)
            if delay_s:
                time.sleep(delay_s)
            return Response(b"{}" if corrupt else BODY, content_type="application/json")

        httpserver.expect_request(BLOB_PATH).respond_with_handler(respond)
        scrapi.stub("/v1/log_event", '{"success": true}', method="POST")
        scrapi.stub("/v1/get_id_lists", '{}', method="POST")
        if sdk_threads is not None:
            extra_options["sdk_runtime_thread_count"] = sdk_threads
        if projection:
            extra_options.setdefault("experimental_flags", set()).add("python_dynamic_config_field_projection")
        sdk = Statsig("secret-lazy-python-test", StatsigOptions(
            specs_url=scrapi.url_for_endpoint("/v2/download_config_specs"),
            id_lists_url=scrapi.url_for_endpoint("/v1/get_id_lists"),
            log_event_url=scrapi.url_for_endpoint("/v1/log_event"),
            enable_lazy_load_dc_to_lazy_load=enabled, disable_all_logging=not logging,
            disable_disk_access=True, disable_remote_telemetry=True,
            disable_country_lookup=True, evaluation_cache=cache,
            **extra_options,
        ))
        sdk.initialize().wait()
        instances.append(sdk)
        return sdk, scrapi

    yield setup
    for release in pending:
        release.set()
    for sdk in instances:
        sdk.shutdown().wait()


def _exposures(sdk, scrapi):
    sdk.flush_events().wait()
    return [event for event in scrapi.get_logged_events()
            if event["eventName"] == "statsig::config_exposure"]


@pytest.mark.parametrize("enabled", [True, False, None])
def test_typed_async_value_metadata_and_exposures_share_one_evaluation(setup_sdk, enabled, monkeypatch):
    sdk, scrapi = setup_sdk(enabled=enabled, delay_s=0.08)
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == (0 if enabled else 1)

    def reject_sync_read(*args, **kwargs):
        raise AssertionError("async typed reads must not evaluate again synchronously")

    monkeypatch.setattr(sdk, "_INTERNAL_get_typed_config", reject_sync_read)
    user = StatsigUser("typed")

    async def read():
        return await asyncio.gather(*(sdk.get_typed_config_async(NAME, user, message_type=Struct)
                                      for _ in range(8)))

    results = asyncio.run(read())
    for result in results:
        assert MessageToDict(result.value) == VALUE
        assert result.details.version == 1
        assert result.value_source == "statsig"
    assert results[0].value is not results[1].value
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    events = _exposures(sdk, scrapi)
    assert len(events) == 1
    assert events[0]["metadata"]["ruleID"] == results[0].rule_id
    with pytest.raises(TypedConfigConversionError):
        asyncio.run(sdk.get_typed_config_async(
            NAME, user, message_type=Int64Value,
            options=DynamicConfigEvaluationOptions(disable_exposure_logging=True)))
    asyncio.run(sdk.get_typed_config_async(
        NAME, StatsigUser("typed-silent"), message_type=Struct,
        options=DynamicConfigEvaluationOptions(disable_exposure_logging=True)))
    assert len(_exposures(sdk, scrapi)) == 1


def test_typed_async_failed_load_does_not_use_packaged_fallback(setup_sdk, tmp_path, monkeypatch):
    sdk, scrapi = setup_sdk(corrupt=True)
    package = packaged_config(tmp_path, monkeypatch, {"default": VALUE})
    with pytest.raises(TypedConfigUnavailableError):
        asyncio.run(sdk.get_typed_config_async(
            NAME, StatsigUser("failed"), message_type=Struct,
            packaged_fallback_package=package))
    assert len(_exposures(sdk, scrapi)) == 1


def test_typed_async_packaged_defaults_and_opt_out_before_initialization(tmp_path, monkeypatch):
    package = packaged_config(tmp_path, monkeypatch, {"default": VALUE})
    sdk = Statsig("secret-typed-packaged", StatsigOptions(
        disable_network=True, disable_all_logging=True, enable_lazy_load_dc_to_lazy_load=True))
    try:
        async def read():
            user = StatsigUser("packaged")
            result = await sdk.get_typed_config_async(
                NAME, user, message_type=Struct, packaged_fallback_package=package)
            assert MessageToDict(result.value) == VALUE
            assert result.value_source == "packaged"
            assert result.details.reason == "PackagedFallback"
            with pytest.raises(TypedConfigUnavailableError):
                await sdk.get_typed_config_async(
                    NAME, user, message_type=Struct, packaged_fallback_package=package,
                    allow_packaged_fallback=False)
        asyncio.run(read())
    finally:
        sdk.shutdown().wait()


@pytest.mark.parametrize("lazy_dc", [None, False, True])
@pytest.mark.parametrize("workers", [1, 5])
def test_first_async_read_loads_local_lists_without_blocking_workers(httpserver, lazy_dc, workers):
    from shared_id_lists_http_server import _specs, changeset

    scrapi = MockScrapi(httpserver)
    body = changeset(["local-member"]).encode()
    scrapi.stub("/v2/download_config_specs", json.dumps(_specs(["members"])))
    scrapi.stub("/v1/get_id_lists", json.dumps({"members": {
        "name": "members", "fileID": "first", "creationTime": 1,
        "size": len(body), "url": httpserver.url_for("/list"),
    }}), method="POST")
    httpserver.expect_request("/list").respond_with_data(body, status=206, headers={
        "Content-Range": f"bytes 0-{len(body) - 1}/{len(body)}",
    })
    scrapi.stub("/v1/log_event", '{"success":true}', method="POST")
    # Statsig shares its owned runtime process-wide. Isolate this call so the
    # one-worker option cannot inherit a runtime created by another test.
    script = """
import asyncio, json, sys
from statsig_python_core import Statsig, StatsigOptions, StatsigUser
sdk = Statsig("secret-local-list", StatsigOptions(
    specs_url=sys.argv[1], id_lists_url=sys.argv[2], log_event_url=sys.argv[3],
    lazy_load_id_lists=True, sdk_runtime_thread_count=int(sys.argv[5]),
    enable_lazy_load_dc_to_lazy_load=json.loads(sys.argv[4]),
    disable_disk_access=True, disable_country_lookup=True, disable_remote_telemetry=True,
))
try:
    assert sdk.initialize().wait(5)
    async def read():
        return await asyncio.gather(*(sdk.get_dynamic_config_async(StatsigUser("local-member"), "membership")
                                      for _ in range(int(sys.argv[5]))))
    for result in asyncio.run(read()):
        assert result.value["member"] is True, result.value
        assert "PartialEvaluation" not in result.details.reason, result.details.reason
    assert sdk.flush_events().wait(5)
finally:
    sdk.shutdown().wait(5)
"""
    result = subprocess.run([
        sys.executable, "-c", script,
        httpserver.url_for("/v2/download_config_specs"),
        httpserver.url_for("/v1/get_id_lists"), httpserver.url_for("/v1/log_event"),
        json.dumps(lazy_dc), str(workers),
    ], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stdout + result.stderr
    events = [event for event in scrapi.get_logged_events()
              if event["eventName"] == "statsig::config_exposure"]
    assert len(events) == 1
    assert events[0]["metadata"]["ruleID"] == "member-0"


@pytest.mark.parametrize("silent", [False, True])
def test_async_scheduling_honors_diagnostic_output_policy(setup_sdk, silent):
    _, scrapi = setup_sdk()
    # Logger state is process-wide. A fresh process gives this test a known debug
    # logger and proves suppression even when another client enables diagnostics.
    script = """
import asyncio, sys
from statsig_python_core import Statsig, StatsigOptions, StatsigUser
primer = Statsig("secret-debug-primer", StatsigOptions(output_log_level="debug", disable_network=True))
sdk = Statsig("secret-silent", StatsigOptions(
    specs_url=sys.argv[1], id_lists_url=sys.argv[2], log_event_url=sys.argv[3],
    output_log_level="debug", enable_lazy_load_dc_to_lazy_load=True,
    experimental_flags={"suppress_diagnostic_output"} if sys.argv[4] == "True" else set(),
    disable_country_lookup=True, disable_remote_telemetry=True, disable_disk_access=True,
))
assert sdk.initialize().wait(5)
print("GETTER_START", flush=True)
result = asyncio.run(sdk.get_dynamic_config_async(StatsigUser("silent"), "lazy_config"))
assert result.value["answer"] == "loaded"
print("GETTER_END", flush=True)
sdk.shutdown().wait(5)
primer.shutdown().wait(5)
"""
    result = subprocess.run([
        sys.executable, "-c", script,
        scrapi.url_for_endpoint("/v2/download_config_specs"),
        scrapi.url_for_endpoint("/v1/get_id_lists"),
        scrapi.url_for_endpoint("/v1/log_event"), str(silent),
    ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=20)
    assert result.returncode == 0, result.stdout
    text = result.stdout.split("GETTER_START", 1)[1].split("GETTER_END", 1)[0]
    for message in ["Spawning task StatsigBasePy", "Executing task StatsigBasePy"]:
        assert (message in text) is (not silent), text


def test_concurrent_async_reads_share_load_and_preserve_exposure_options(setup_sdk):
    sdk, scrapi = setup_sdk()
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 0
    user = StatsigUser("user")

    async def read():
        return await asyncio.gather(*(sdk.get_dynamic_config_async(user, NAME) for _ in range(12)))

    for result in asyncio.run(read()):
        assert result.value == VALUE
        assert result.get_string("answer", "fallback") == "loaded"
        assert "Unavailable" not in result.details.reason
    disabled = asyncio.run(sdk.get_dynamic_config_async(
        StatsigUser("disabled"), NAME, DynamicConfigEvaluationOptions(disable_exposure_logging=True)))
    assert disabled.value == VALUE
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    assert len(_exposures(sdk, scrapi)) == 1


def test_failed_async_load_returns_defaults_with_exposure(setup_sdk):
    sdk, scrapi = setup_sdk(corrupt=True)
    result = asyncio.run(sdk.get_dynamic_config_async(StatsigUser("failed"), NAME))
    assert result.value == {}
    assert result.get_string("answer", "fallback") == "fallback"
    assert "Unavailable" in result.details.reason
    assert len(_exposures(sdk, scrapi)) == 1


@pytest.mark.parametrize("enabled", [None, False])
def test_async_getter_preserves_default_eager_behavior(setup_sdk, enabled):
    sdk, scrapi = setup_sdk(enabled=enabled)
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    result = asyncio.run(sdk.get_dynamic_config_async(StatsigUser("eager"), NAME))
    assert result.value == VALUE
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1


@pytest.mark.parametrize("use_cache", [False, True])
def test_async_getter_preserves_frozen_values_and_evaluation_cache(setup_sdk, use_cache):
    sdk, scrapi = setup_sdk(cache=EvaluationCache() if use_cache else None)
    user = StatsigUser("frozen")
    options = DynamicConfigEvaluationOptions(freeze_value=True)
    first = asyncio.run(sdk.get_dynamic_config_async(user, NAME, options))
    second = asyncio.run(sdk.get_dynamic_config_async(user, NAME, options))
    assert first.value == second.value == VALUE
    with pytest.raises(TypeError):
        second.value["nested"]["enabled"] = False
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1


def test_async_getter_settles_after_sdk_shutdown(setup_sdk):
    sdk, scrapi = setup_sdk()
    sdk.shutdown().wait()

    async def read():
        return await asyncio.wait_for(sdk.get_dynamic_config_async(StatsigUser("shutdown"), NAME), 2)

    result = asyncio.run(read())
    assert result.value == {}
    assert "Unavailable" in result.details.reason
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 0


def test_async_cache_hit_survives_clear_before_coroutine_resumes(setup_sdk, monkeypatch):
    cache = EvaluationCache()
    sdk, scrapi = setup_sdk(cache=cache)
    user = StatsigUser("cache-clear")
    first = asyncio.run(sdk.get_dynamic_config_async(user, NAME))
    assert first.value == VALUE
    assert cache.entry_count == 1
    wrap_future = asyncio.wrap_future

    async def clear_after_native_completion(future):
        raw = await wrap_future(future)
        assert raw["__statsig_dynamic_returnable_cache_hit"] is True
        assert "value" not in raw
        cache.clear()
        return raw

    monkeypatch.setattr(asyncio, "wrap_future", clear_after_native_completion)
    second = asyncio.run(sdk.get_dynamic_config_async(user, NAME))
    assert second.value is first.value
    assert second.value == VALUE
    assert second.details.reason == first.details.reason
    assert cache.entry_count == 0
    assert cache.hits == 1
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1


@pytest.mark.parametrize("typed", [False, True])
def test_cancelled_async_read_has_no_exposure_and_other_waiter_keeps_shared_load(setup_sdk, typed):
    started, release = threading.Event(), threading.Event()
    sdk, scrapi = setup_sdk(delayed=(started, release))

    def get(user_id):
        user = StatsigUser(user_id)
        return (sdk.get_typed_config_async(NAME, user, message_type=Struct) if typed
                else sdk.get_dynamic_config_async(user, NAME))

    async def read():
        cancelled = asyncio.create_task(get("cancelled"))
        assert await asyncio.to_thread(started.wait, 3)
        live = asyncio.create_task(get("live"))
        await asyncio.sleep(0)
        cancelled.cancel()
        with pytest.raises(asyncio.CancelledError):
            await cancelled
        # Let asyncio propagate cancellation to the concurrent native Future.
        await asyncio.sleep(0)
        release.set()
        return await asyncio.wait_for(live, 3)

    result = asyncio.run(read())
    assert (MessageToDict(result.value) if typed else result.value) == VALUE
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    events = _exposures(sdk, scrapi)
    assert len(events) == 1
    assert events[0]["user"]["userID"] == "live"


def test_shutdown_settles_an_already_waiting_python_getter(setup_sdk):
    started, release = threading.Event(), threading.Event()
    sdk, scrapi = setup_sdk(delayed=(started, release), logging=False)

    async def read():
        pending = asyncio.create_task(sdk.get_dynamic_config_async(StatsigUser("shutdown"), NAME))
        assert await asyncio.to_thread(started.wait, 3)
        assert sdk.shutdown().wait(2)
        release.set()
        return await asyncio.wait_for(pending, 2)

    result = asyncio.run(read())
    assert result.value == {}
    assert "Unavailable" in result.details.reason
    assert scrapi.get_logged_events() == []
