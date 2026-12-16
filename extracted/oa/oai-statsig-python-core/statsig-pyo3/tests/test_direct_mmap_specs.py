"""Each worker imports the SDK in a fresh interpreter and attaches its own archive."""

import json
import os
import subprocess
import sys
from urllib.parse import urljoin

from statsig_python_core import (
    Statsig,
    StatsigOptions,
    StatsigUser,
)
from werkzeug.wrappers import Response

KEYS = ("secret-direct-first", "secret-direct-second")
MMAP_ENV = "STATSIG_ENABLE_MMAP_SPECS"
EXPERIMENT = "test_experiment_no_targeting"


def test_fresh_process_attaches_and_refreshes(httpserver, tmp_path):
    from mock_scrapi import MockScrapi
    from utils import get_test_data_resource

    path = "/v2/download_config_specs"
    requests = {key: [] for key in KEYS}
    logs = MockScrapi(httpserver)
    logs.stub("/v1/log_event", response='{"success": true}', method="POST")

    def respond(request):
        key = request.headers["STATSIG-API-KEY"]
        since = request.args.get("sinceTime")
        requests[key].append(since)
        if key == KEYS[1] and since is not None:
            return Response('{"has_updates":false}', content_type="application/json")
        specs = json.loads(get_test_data_resource("eval_proj_dcs.json"))
        generation = 2 if since else 1
        value = 10 * KEYS.index(key) + generation
        specs.update(time=generation, checksum=f"generation-{value}")
        if generation == 1:
            specs.setdefault("sdk_configs", {})[
                f"expo_callsite_logging_experiment::{EXPERIMENT}"
            ] = 1
        else:
            specs.pop("sdk_configs", None)
        config = specs["dynamic_configs"]["big_number"]
        config.update(
            defaultValue={"value": value}, version=generation, checksum=str(value)
        )
        return Response(json.dumps(specs), content_type="application/json")

    httpserver.expect_request(path).respond_with_handler(respond)
    env = _worker_env(tmp_path)
    httpserver.expect_request("/v1/get_id_lists").respond_with_json({})
    url = httpserver.url_for(path)
    _run(env, url, "publish", *KEYS)
    # Ship only the evaluator mmap and commit manifest to these fresh workers.
    interned_archives = list(tmp_path.rglob("*_v*_interned_store.mmap"))
    assert len(interned_archives) == len(KEYS)
    for archive in interned_archives:
        archive.unlink()
    _run({**env, MMAP_ENV: "1"}, url, "worker")
    assert requests == {key: [None, "1"] for key in KEYS}
    exposures = [
        (e["user"]["userID"], e["metadata"].get("exposure_source_function"))
        for e in logs.get_logged_events()
        if e["eventName"] == "statsig::config_exposure"
        and e["metadata"]["config"] == EXPERIMENT
    ]
    assert sorted(exposures) == [
        ("after-0", None),  # Full response revoked callsite logging.
        ("after-1", "_worker"),  # Unchanged response retained it.
        ("before-0", "_worker"),
        ("before-1", "_worker"),
    ]


def test_disabled_worker_uses_ordinary_initialization(httpserver, tmp_path):
    from utils import get_test_data_resource

    path = "/v2/download_config_specs"
    specs = get_test_data_resource("eval_proj_dcs.json")
    httpserver.expect_request(path).respond_with_data(
        specs, content_type="application/json"
    )
    key = "secret-direct-control"
    httpserver.expect_request("/v1/get_id_lists").respond_with_json({})
    url = httpserver.url_for(path)
    env = _worker_env(tmp_path)
    _run(env, url, "publish", key)
    for value in (None, "0", "true"):
        if value is not None:
            env[MMAP_ENV] = value
        _run(env, url, "disabled", key)
    cursors = [
        request.args.get("sinceTime")
        for request, _ in httpserver.log
        if request.path == path
    ]
    assert cursors == [None] * 4


def _worker_env(tmp_path):
    directory = str(tmp_path)
    env = {**os.environ, "TMPDIR": directory, "TMP": directory, "TEMP": directory}
    env.pop("STATSIG_DISABLE_MMAP_V2_WRITE", None)
    env.pop("STATSIG_ENABLE_MMAP_V3_WRITE", None)
    env.pop(MMAP_ENV, None)
    return env


def _run(env, url, mode, *keys):
    if mode == "publish":
        env = {**env, "STATSIG_ENABLE_MMAP_V3_WRITE": "1"}
    subprocess.run(
        [sys.executable, __file__, url, mode, *keys], env=env, check=True, timeout=15
    )


def _disabled_worker(key, url):
    options = StatsigOptions(
        specs_url=url,
        disable_all_logging=True,
        disable_country_lookup=True,
        id_lists_url=urljoin(url, "/v1/get_id_lists"),
    )
    sdk = Statsig(key, options, mmap_specs_max_age_seconds=60)
    try:
        assert not sdk.is_config_spec_ready()
        details = sdk.initialize_with_details().result(timeout=5)
        assert details.init_success and details.source == "Network"
    finally:
        assert sdk.shutdown().wait(5)


def _worker(url):
    sdks = []
    for i, key in enumerate(KEYS):
        user = StatsigUser(f"before-{i}")
        options = StatsigOptions(
            specs_url=url,
            specs_sync_interval_ms=60_000,
            log_event_url=urljoin(url, "/v1/log_event"),
            output_log_level="none",
            disable_country_lookup=True,
            id_lists_url=urljoin(url, "/v1/get_id_lists"),
        )
        constructor = Statsig if i == 0 else Statsig.new_shared
        sdk = constructor(key, options, mmap_specs_max_age_seconds=60)
        sdks.append(sdk)
        gate = sdk.get_feature_gate(user, "test_public")
        assert gate.value and gate.details.reason == "Bootstrap:Recognized"
        assert sdk.get_dynamic_config(user, "big_number").value["value"] == 10 * i + 1
        assert (
            sdk.get_experiment(user, EXPERIMENT).details.reason
            == "Bootstrap:Recognized"
        )
        details = sdk.initialize_with_details().result(timeout=5)
        assert details.init_success
        assert details.source == ("Network" if i == 0 else "Bootstrap")
        assert sdk.get_dynamic_config(user, "big_number").value["value"] == (
            2 if i == 0 else 11
        )
        sdk.get_experiment(StatsigUser(f"after-{i}"), EXPERIMENT)
    for sdk in sdks:
        assert sdk.shutdown().wait(5)


if __name__ == "__main__":
    url, mode, *keys = sys.argv[1:]
    if mode == "publish":
        for key in keys:
            Statsig.publish_mmap_specs(key, url).result(timeout=5)
    elif mode == "disabled":
        _disabled_worker(keys[0], url)
    else:
        _worker(url)
