import asyncio
import os
import subprocess
import sys
import threading
import time

import pytest
from statsig_python_core import (
    BulkEvaluationOptions,
    DynamicConfigEvaluationOptions,
    EvaluationCache,
    StatsigUser,
    StatsigUserContext,
)
from test_lazy_dynamic_config_async import BLOB_PATH, NAME, VALUE, _exposures

# Register the shared fixture without shadowing an imported name in each test.
pytest_plugins = ["test_lazy_dynamic_config_async"]


def test_sync_timeout_returns_defaults_then_shared_background_load_warms_cache(setup_sdk):
    request_started, release = threading.Event(), threading.Event()
    sdk, scrapi = setup_sdk(delayed=(request_started, release))
    started = time.monotonic()
    result = sdk.get_dynamic_config(StatsigUser("timed-out"), NAME)
    assert time.monotonic() - started < 0.5
    assert result.value == {}
    assert "Unavailable" in result.details.reason
    assert result.get_string("answer", "fallback") == "fallback"
    assert request_started.wait(2), "the sync getter must start the download"
    release.set()
    ready = asyncio.run(sdk.get_dynamic_config_async(
        StatsigUser("joiner"), NAME,
        DynamicConfigEvaluationOptions(disable_exposure_logging=True),
    ))
    assert ready.value == VALUE
    assert len(_exposures(sdk, scrapi)) == 1
    warm = sdk.get_dynamic_config(StatsigUser("warm"), NAME)
    assert warm.value == VALUE
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    assert len(_exposures(sdk, scrapi)) == 2


@pytest.mark.parametrize("route", ["standard", "context", "projection", "typed", "bulk"])
def test_sync_routes_preserve_frozen_results_after_shared_background_load(setup_sdk, route):
    request_started, release = threading.Event(), threading.Event()
    sdk, scrapi = setup_sdk(delayed=(request_started, release), sdk_threads=1,
                            cache=EvaluationCache(), projection=True)
    user = StatsigUser("cold")
    context = StatsigUserContext()
    options = DynamicConfigEvaluationOptions(disable_exposure_logging=True, freeze_value=True)

    def read():
        if route == "standard":
            result = sdk.get_dynamic_config(user, NAME, options)
        elif route == "context":
            result = sdk.get_dynamic_config_with_context(context, NAME, "cold", options=options)
        elif route == "projection":
            result = sdk.get_dynamic_config_fields(user, NAME, ["answer", "nested"], options)
        elif route == "typed":
            raw = sdk._INTERNAL_get_typed_config(user, NAME, options)
            return raw.get("value", {}), raw["__typed_usable"]
        else:
            raw = sdk.bulk_evaluate(user, BulkEvaluationOptions(
                feature_gate_filter=[], dynamic_config_filter=[NAME], experiment_filter=[],
                layer_filter=[], freeze_dynamic_configs=True,
            ))["dynamic_configs"][NAME]
            return raw.get("value", {}), "Unavailable" not in raw["details"]["reason"]
        return result.value, "Unavailable" not in result.details.reason

    started = time.monotonic()
    cold_value, cold_usable = read()
    assert time.monotonic() - started < 0.5
    assert cold_value == {}
    assert not cold_usable

    assert request_started.wait(2), "the sync route must start the download"
    release.set()
    ready = asyncio.run(sdk.get_dynamic_config_async(user, NAME, options))
    assert ready.value == VALUE
    value, usable = read()
    assert usable
    assert value == VALUE
    if route != "typed":
        with pytest.raises(TypeError):
            value["nested"]["enabled"] = False
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    assert _exposures(sdk, scrapi) == []


def test_timed_out_typed_logs_exposure_and_bulk_retains_a_token(setup_sdk):
    request_started, release = threading.Event(), threading.Event()
    sdk, scrapi = setup_sdk(delayed=(request_started, release))
    user = StatsigUser("unavailable")
    typed = sdk._INTERNAL_get_typed_config(user, NAME)
    assert not typed["__typed_usable"]
    assert typed.get("value", {}) == {}
    bulk = sdk.bulk_evaluate(StatsigUser("bulk-unavailable"), BulkEvaluationOptions(
        feature_gate_filter=[], dynamic_config_filter=[NAME], experiment_filter=[], layer_filter=[],
    ))["dynamic_configs"][NAME]
    assert bulk.get("value", {}) == {}
    assert bulk["exposureToken"] is not None
    assert request_started.wait(2), "the sync getters must start the download"
    release.set()
    assert len(_exposures(sdk, scrapi)) == 1
    assert sdk.log_delayed_exposure(bulk["exposureToken"])
    logged = _exposures(sdk, scrapi)
    assert len(logged) == 2
    assert all("Unavailable" in event["metadata"]["reason"] for event in logged)


@pytest.mark.parametrize("route", ["standard", "context_value", "typed_observer"])
def test_cold_sync_routes_release_gil_for_in_process_download(setup_sdk, route):
    sdk, scrapi = setup_sdk(experimental_flags={"python_dynamic_context_value_reason"})
    user = StatsigUser("gil-check")
    options = DynamicConfigEvaluationOptions(disable_exposure_logging=True)
    if route == "context_value":
        value, reason = sdk.get_dynamic_config_value_with_context(
            StatsigUserContext(), NAME, "gil-check", None, options,
        )
    elif route == "typed_observer":
        raw = sdk._INTERNAL_typed_config_context(user, NAME).get_evaluation()
        value, reason = raw.get("value", {}), raw["details"]["reason"]
    else:
        result = sdk.get_dynamic_config(user, NAME, options)
        value, reason = result.value, result.details.reason
    assert value == VALUE, reason
    assert "Unavailable" not in reason
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    assert _exposures(sdk, scrapi) == []


def test_bulk_cold_configs_share_one_deadline(setup_sdk):
    from test_lazy_dynamic_config_async import _config
    names = [f"cold_{index}" for index in range(8)]
    request_started, release = threading.Event(), threading.Event()
    sdk, _ = setup_sdk(configs={name: _config() for name in names},
                       delayed=(request_started, release))
    options = BulkEvaluationOptions(
        feature_gate_filter=[], dynamic_config_filter=names,
        experiment_filter=[], layer_filter=[],
    )
    user = StatsigUser("bulk-deadline")
    started = time.monotonic()
    results = sdk.bulk_evaluate(user, options)["dynamic_configs"]
    elapsed = time.monotonic() - started
    assert elapsed < 0.15, f"eight waits accumulated: {elapsed:.3f}s"
    assert set(results) == set(names)
    for result in results.values():
        assert result.get("value", {}) == {}
        assert "Unavailable" in result["details"]["reason"]
        assert result["exposureToken"] is not None

    assert request_started.wait(2), "the sync bulk getter must start the download"
    release.set()

    async def join_downloads():
        return await asyncio.gather(*(sdk.get_dynamic_config_async(user, name) for name in names))

    assert all(result.value == VALUE for result in asyncio.run(join_downloads()))
    warm = sdk.bulk_evaluate(user, options)["dynamic_configs"]
    assert all(result["value"] == VALUE for result in warm.values())


def test_sync_wait_releases_gil_for_a_cold_local_list_even_when_config_is_eager(httpserver):
    import json
    from mock_scrapi import MockScrapi
    from shared_id_lists_http_server import _specs, changeset
    from statsig_python_core import Statsig, StatsigOptions

    scrapi = MockScrapi(httpserver)
    body = changeset(["local-member"]).encode()
    scrapi.stub("/specs", json.dumps(_specs(["members"])))
    scrapi.stub("/ids", json.dumps({"members": {
        "name": "members", "fileID": "first", "creationTime": 1,
        "size": len(body), "url": httpserver.url_for("/list"),
    }}), method="POST")
    httpserver.expect_request("/list").respond_with_data(body, status=206, headers={
        "Content-Range": f"bytes 0-{len(body) - 1}/{len(body)}",
    })
    scrapi.stub("/v1/log_event", '{"success":true}', method="POST")
    sdk = Statsig("secret-local-list-gil", StatsigOptions(
        specs_url=httpserver.url_for("/specs"), id_lists_url=httpserver.url_for("/ids"),
        log_event_url=httpserver.url_for("/v1/log_event"),
        lazy_load_id_lists=True, enable_lazy_load_dc_to_lazy_load=True,
        disable_disk_access=True, disable_country_lookup=True, disable_remote_telemetry=True,
    ))
    try:
        assert sdk.initialize().wait(5)
        result = sdk.get_dynamic_config(StatsigUser("local-member"), "membership")
        assert result.value == {"member": True}
        assert "PartialEvaluation" not in result.details.reason
        assert sdk.flush_events().wait(5)
        events = [event for event in scrapi.get_logged_events()
                  if event["eventName"] == "statsig::config_exposure"]
        assert len(events) == 1
        assert events[0]["metadata"]["ruleID"] == "member-0"
    finally:
        sdk.shutdown().wait(5)


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires os.fork")
@pytest.mark.parametrize("slow_worker", [False, True])
def test_parent_cold_sync_reads_recreate_owned_runtime_after_fork(setup_sdk, httpserver, slow_worker):
    import hashlib
    import json
    from werkzeug import Response
    from test_lazy_dynamic_config_async import _config

    _, scrapi = setup_sdk()
    next_body = json.dumps({"answer": "refreshed"}, separators=(",", ":")).encode()
    next_sha = hashlib.sha256(next_body).hexdigest()
    next_path = f"/v1/dynamic_config_value/{next_sha}"
    next_config = _config()
    next_config.update(version=2, checksum="2", defaultValue={"value": next_path})
    next_config["remoteConfigMetadata"].update(sha256=next_sha, byteLength=len(next_body))
    specs_requests = 0

    def specs_response(request):
        nonlocal specs_requests
        specs_requests += 1
        version = 1 if specs_requests == 1 else 2
        return Response(json.dumps({
            "dynamic_configs": {NAME: _config() if version == 1 else next_config},
            "feature_gates": {}, "layer_configs": {}, "condition_map": {},
            "experiment_to_layer": {}, "has_updates": True, "time": version,
            "checksum": f"snapshot-{version}", "company_id": "lazy-python-test",
            "response_format": "dcs-v2",
        }), content_type="application/json")

    def next_value_response(request):
        with scrapi.lock:
            scrapi.requests.append(request)
        return Response(next_body, content_type="application/json")

    httpserver.expect_request("/parent-after-fork-specs").respond_with_handler(specs_response)
    httpserver.expect_request(next_path).respond_with_handler(next_value_response)
    # Isolate the process-global runtime and exercise the real Python pre-fork
    # hook. The HTTP fixture remains outside the process doing the fork.
    script = """
import os, sys, threading, time
from statsig_python_core import Statsig, StatsigOptions, StatsigUser
release = threading.Event()
release.set()
starts = []
def worker_started():
    starts.append(threading.current_thread().name)
    assert release.wait(5)
sdk = Statsig("secret-parent-after-fork", StatsigOptions(
    specs_url=sys.argv[1], id_lists_url=sys.argv[2], log_event_url=sys.argv[3],
    enable_lazy_load_dc_to_lazy_load=True, sdk_runtime_thread_count=1,
    runtime_thread_start_callback=worker_started,
    disable_disk_access=True, disable_country_lookup=True, disable_remote_telemetry=True,
    disable_all_logging=True,
))
try:
    assert sdk.initialize().wait(5)
    before = len(starts)
    child = os.fork()
    if child == 0:
        os._exit(0)
    assert os.waitpid(child, 0)[1] == 0
    slow = sys.argv[4] == "True"
    if slow:
        release.clear()
    user = StatsigUser("parent")
    began = time.monotonic()
    result = sdk.get_dynamic_config(user, "lazy_config")
    elapsed = time.monotonic() - began
    assert elapsed < 0.2, elapsed
    if slow:
        assert result.value == {}, result.value
        assert "Unavailable" in result.details.reason, result.details.reason
        release.set()
    # No async getter or other SDK operation can repair the runtime for us.
    deadline = time.monotonic() + 2
    while result.value == {} and time.monotonic() < deadline:
        time.sleep(0.01)
        result = sdk.get_dynamic_config(user, "lazy_config")
    assert result.value.get("answer") == "loaded", result.details.reason
    # Tokio invokes this callback for blocking-pool threads too. The Rust
    # regression separately checks the exact configured worker count.
    assert len(starts) > before, starts
    # Fetch a newer spec on the existing instance after its cold v1 read has
    # recovered. Only the refresh worker may hydrate this retained fallback;
    # repeated sync reads must eventually see v2 without an async getter.
    assert sdk.initialize().wait(5)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        result = sdk.get_dynamic_config(user, "lazy_config")
        if result.value.get("answer") == "refreshed":
            break
        time.sleep(0.01)
    assert result.value.get("answer") == "refreshed", result.value
finally:
    release.set()
    assert sdk.shutdown().wait(5)
"""
    result = subprocess.run([
        sys.executable, "-c", script,
        scrapi.url_for_endpoint("/parent-after-fork-specs"),
        scrapi.url_for_endpoint("/v1/get_id_lists"),
        scrapi.url_for_endpoint("/v1/log_event"), str(slow_worker),
    ], capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stdout + result.stderr
    assert scrapi.times_called_for_endpoint(BLOB_PATH) == 1
    assert scrapi.times_called_for_endpoint(next_path) == 1
