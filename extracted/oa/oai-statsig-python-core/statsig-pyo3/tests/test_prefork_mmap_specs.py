import json
import multiprocessing
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from threading import Event
from urllib.parse import urljoin

import pytest
from statsig_python_core import (
    DataStore,
    InternedStore,
    MmapSpecs,
    Statsig,
    StatsigOptions,
    StatsigUser,
)
from werkzeug.wrappers import Response

KEY = "secret-prefork"
LEGACY_KEY = "secret-prefork-v2"
MMAP_ENV = "STATSIG_ENABLE_MMAP_SPECS"
SPECS_PATH = "/v2/download_config_specs"


def _publish_and_run(httpserver, tmp_path, scenario):
    from test_direct_mmap_specs import _run, _worker_env

    httpserver.expect_request("/v1/get_id_lists").respond_with_json({})
    url = httpserver.url_for(SPECS_PATH)
    env = {**_worker_env(tmp_path), MMAP_ENV: "1"}
    _run(env, url, "publish", KEY)
    if scenario in ("prefork-batch", "sharing-report"):
        subprocess.run(
            [sys.executable, __file__, "publish-v2", url],
            env=env,
            check=True,
            timeout=15,
        )
    subprocess.run(
        [sys.executable, __file__, scenario, url], env=env, check=True, timeout=25
    )


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires fork")
@pytest.mark.parametrize(
    "scenario", ["prefork-handle", "prefork-batch", "prefork-failed-refresh"]
)
def test_children_bootstrap_from_parent_and_refresh_independently(
    httpserver, tmp_path, scenario
):
    from utils import get_test_data_resource

    requests = {KEY: [], LEGACY_KEY: []}
    specs = json.loads(get_test_data_resource("eval_proj_dcs.json"))

    def respond(request):
        since = request.args.get("sinceTime")
        key = request.headers["STATSIG-API-KEY"]
        if key == KEY and since:
            assert request.path == "/worker" + SPECS_PATH
            assert request.args["checksum"] == "generation1"
        requests[key].append(since)
        if since and scenario == "prefork-failed-refresh":
            return Response(status=503)
        generation = 1 if len(requests[key]) == 1 else 2
        value = generation if key == KEY else 10 + generation
        specs.update(time=generation, checksum=f"generation{generation}")
        specs["sdk_configs"] = {"prefork_marker": 1}
        specs["dynamic_configs"]["big_number"].update(
            defaultValue={"value": value},
            checksum=str(value),
            version=generation,
        )
        return Response(json.dumps(specs), content_type="application/json")

    httpserver.expect_request(SPECS_PATH).respond_with_handler(respond)
    httpserver.expect_request("/worker" + SPECS_PATH).respond_with_handler(respond)
    _publish_and_run(httpserver, tmp_path, scenario)
    assert requests[KEY] == [None, "1", "1"]
    if scenario == "prefork-batch":
        assert requests[LEGACY_KEY] == [None, None, None]


def _child(bootstrap_kwargs, url, use_shared_sdk, refresh_fails):
    options = StatsigOptions(
        specs_url=urljoin(url, "/worker" + SPECS_PATH),
        specs_sync_interval_ms=60_000,
        state_read_primary_attempts=1,
        disable_all_logging=True,
        disable_country_lookup=True,
        id_lists_url=urljoin(url, "/v1/get_id_lists"),
    )
    if not use_shared_sdk:
        with pytest.MonkeyPatch.context() as env:
            env.setenv(MMAP_ENV, "0")
            worker = Statsig(KEY, options, **bootstrap_kwargs)
            try:
                assert not worker.is_config_spec_ready()
            finally:
                assert worker.shutdown().wait(5)
    constructor = Statsig.new_shared if use_shared_sdk else Statsig
    if bootstrap_kwargs:
        with pytest.raises(ValueError, match="mutually exclusive"):
            constructor(KEY, options, **bootstrap_kwargs, mmap_specs_max_age_seconds=60)
    if not bootstrap_kwargs and use_shared_sdk:
        # The manifest is gone. A worker limit must use the inherited snapshot.
        sdk = constructor(KEY, options, mmap_specs_max_age_seconds=60)
    else:
        sdk = constructor(KEY, options, **bootstrap_kwargs)
    user = StatsigUser("prefork-user")
    try:
        config = sdk.get_dynamic_config(user, "big_number")
        assert config.value["value"] == 1
        assert config.details.reason == "Bootstrap:Recognized"
        assert sdk._sdk_config_enabled("prefork_marker")
        if refresh_fails:
            details = sdk.initialize_with_details().result(timeout=5)
            assert details.init_success and sdk.is_initialized()
            assert details.is_config_spec_ready and details.source == "Bootstrap"
            assert details.failure_details is not None
            assert sdk.get_dynamic_config(user, "big_number").value["value"] == 1
            return
        if bootstrap_kwargs:
            details = sdk.initialize_with_details().result(timeout=5)
            assert details.init_success and details.source == "Network"
        else:
            assert sdk.initialize().wait(5)
            _check_v2_worker(options, user)
        assert sdk.get_dynamic_config(user, "big_number").value["value"] == 2
    finally:
        assert sdk.shutdown().wait(5)


def _check_v2_worker(options, user):
    assert InternedStore.mmap_reader_memory_snapshot().loaded_generation_count == 1
    sdk = Statsig(LEGACY_KEY, options)
    try:
        assert not sdk.is_config_spec_ready()
        assert sdk.initialize_with_details().result(timeout=5).init_success
        assert sdk.get_dynamic_config(user, "big_number").value["value"] == 12
    finally:
        assert sdk.shutdown().wait(5)


def _preload(batch):
    if batch:
        report = InternedStore.preload_mmap(required=KEY, mode="worker_bootstrap")
        assert report.loaded == 1
        return {}
    handle = MmapSpecs.load(KEY)
    assert handle is not None
    return {"preloaded_mmap_specs": handle}


@pytest.mark.parametrize("scenario", ["batch-report", "sharing-report"])
def test_preload_reports_required_and_optional_keys(httpserver, tmp_path, scenario):
    from utils import get_test_data_resource

    httpserver.expect_request(SPECS_PATH).respond_with_data(
        get_test_data_resource("eval_proj_dcs.json"), content_type="application/json"
    )
    _publish_and_run(httpserver, tmp_path, scenario)


def _check_batch_report(url):
    missing = "secret-unpublished"
    options = {"mode": "worker_bootstrap", "max_age_seconds": 60}
    # Optional misses and required failures must leave the parent free to retry.
    report = InternedStore.preload_mmap(optional=missing, **options)
    assert report.loaded == 0 and report.skipped_optional_indexes == [0]
    with pytest.raises(RuntimeError) as failure:
        InternedStore.preload_mmap(required=[KEY, missing], **options)
    assert failure.value.error_name == "InvalidOperation"
    report = InternedStore.preload_mmap(
        required=KEY, optional=[missing, KEY], **options
    )
    assert report.loaded == 1 and report.skipped_optional_indexes == [0, 1]
    assert report.required_formats == ["v3"]
    assert report.optional_formats == [None, None]

    sdk = Statsig(
        missing,
        StatsigOptions(
            specs_url=url, disable_all_logging=True, disable_country_lookup=True
        ),
    )
    try:
        assert not sdk.is_config_spec_ready()
    finally:
        assert sdk.shutdown().wait(5)


def _preload_mixed_batch(directory):
    keys = [LEGACY_KEY, KEY]
    (manifest,) = (
        path
        for path in directory.glob("*_manifest.json")
        if "v3" in json.loads(path.read_bytes())
    )
    original = manifest.read_bytes()
    publication = json.loads(original)
    assert "v2" in publication
    # Even with a working V2 for both keys, a broken V3 must reject the batch.
    del publication["v3"]
    for invalid in ({"v3": None}, {"v3_split": {}}):
        manifest.write_text(json.dumps({**publication, **invalid}))
        with pytest.raises(RuntimeError, match="Manifest lists V3"):
            InternedStore.preload_mmap(required=keys, mode="worker_bootstrap")
        assert InternedStore.mmap_reader_memory_snapshot() is None
    manifest.write_bytes(original)

    (archive,) = directory.glob("*.v3.mmap")
    hidden = archive.rename(archive.with_suffix(".missing"))
    with pytest.raises(RuntimeError, match="Manifest lists V3"):
        InternedStore.preload_mmap(required=keys, mode="worker_bootstrap")
    hidden.rename(archive)

    report = InternedStore.preload_mmap(required=keys, mode="worker_bootstrap")
    assert report.loaded == 2
    assert report.required_formats == ["v2", "v3"]


def _run_workers(*workers, timeout):
    try:
        for child in workers:
            child.start()
        for child in workers:
            child.join(timeout)
            assert child.exitcode == 0, child
    finally:
        for child in workers:
            if child.is_alive():
                child.kill()
                child.join()


def _prefork_parent(url, scenario):
    refresh_fails = scenario == "prefork-failed-refresh"
    directory = Path(tempfile.gettempdir(), "statsig-interned-store")
    if scenario == "prefork-batch":
        _preload_mixed_batch(directory)
        bootstrap_kwargs = {}
    else:
        bootstrap_kwargs = _preload(batch=scenario != "prefork-handle")
    # Both children must use the inherited mappings.
    for manifest in directory.glob("*_manifest.json"):
        manifest.unlink()
    # A replacement worker must still inherit generation 1.
    for use_shared_sdk in (False, True):
        child = multiprocessing.get_context("fork").Process(
            target=_child, args=(bootstrap_kwargs, url, use_shared_sdk, refresh_fails)
        )
        _run_workers(child, timeout=10)


def _store_request_cursors(httpserver, tmp_path, scenario):
    from utils import get_test_data_resource

    specs = json.loads(get_test_data_resource("eval_proj_dcs.json"))
    specs.update(time=1, checksum="generation1")
    httpserver.expect_request(SPECS_PATH).respond_with_json(specs)
    _publish_and_run(httpserver, tmp_path, scenario)
    return Counter(
        request.args.get("sinceTime")
        for request, _ in httpserver.log
        if request.path == SPECS_PATH
    )


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires fork")
@pytest.mark.parametrize("scenario", ["store-roles-handle", "store-roles-batch"])
def test_workers_elect_one_writer_after_preload(httpserver, tmp_path, scenario):
    # The publisher and writer fetch full specs. The follower sends the saved timestamp.
    assert _store_request_cursors(httpserver, tmp_path, scenario) == {None: 2, "1": 1}


def test_unknown_role_fetches_full_specs_for_a_writer(httpserver, tmp_path):
    # Both the publisher and the worker need a full response.
    assert _store_request_cursors(httpserver, tmp_path, "unknown-role") == {None: 2}


def _store_options(url, store):
    return StatsigOptions(
        specs_url=url,
        data_store=store,
        id_lists_url=urljoin(url, "/v1/get_id_lists"),
        disable_all_logging=True,
        disable_country_lookup=True,
    )


def _check_unknown_role(url):
    published = Event()

    class Writer(DataStore):
        initialized = False

        def is_read_only(self):
            if not self.initialized:
                raise RuntimeError("Store has not initialized yet")
            return False

        def initialize(self):
            self.initialized = True

        def set(self, key, value, time=None):
            published.set()

    _preload(batch=True)
    sdk = Statsig(KEY, _store_options(url, Writer()))
    try:
        assert not sdk.is_config_spec_ready()
        details = sdk.initialize_with_details().result(timeout=5)
        assert details.init_success and details.source == "Network"
        assert published.wait(5)
    finally:
        assert sdk.shutdown().wait(5)


def test_instance_read_only_callback_is_preserved():
    class Follower(DataStore):
        def __init__(self):
            self.is_read_only = lambda: True
            super().__init__()

    assert Follower().is_read_only_fn()


def _check_store_roles(url, batch):
    import fcntl

    class SharedStore(DataStore):
        reader = None

        def is_read_only(self):
            if self.reader is None:
                try:
                    fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    self.reader = False
                except BlockingIOError:
                    self.reader = True
            return self.reader

        def set(self, key, value, time=None):
            self.wrote.set()

    store = SharedStore()
    options = _store_options(url, store)
    bootstrap_kwargs = _preload(batch)
    assert store.reader is None
    context = multiprocessing.get_context("fork")
    elected = context.Barrier(2)

    def worker():
        store.wrote = Event()
        with (Path(tempfile.gettempdir()) / "leader.lock").open("a") as store.lock:
            sdk = Statsig(KEY, options, **bootstrap_kwargs)
            try:
                assert sdk.is_config_spec_ready() is store.reader
                # Keep the writer's lock until both workers have chosen a role.
                elected.wait(timeout=5)
                details = sdk.initialize_with_details().result(timeout=5)
                assert details.init_success
                if store.reader:
                    assert details.source == "Bootstrap"
                    assert not store.wrote.is_set()
                else:
                    assert details.source == "Network"
                    assert store.wrote.wait(5)
            finally:
                assert sdk.shutdown().wait(5)

    workers = [context.Process(target=worker) for _ in range(2)]
    _run_workers(*workers, timeout=15)


if __name__ == "__main__":
    scenario, url = sys.argv[1:]
    if scenario == "publish-v2":
        assert InternedStore.fetch_and_write_mmap(LEGACY_KEY, url).wait(5)
    elif scenario == "unknown-role":
        _check_unknown_role(url)
    elif scenario == "sharing-report":
        report = InternedStore.preload_mmap(KEY, optional=LEGACY_KEY)
        assert report.required_formats == ["v3"]
        assert report.optional_formats == ["v2"]
        sdk = Statsig(KEY, StatsigOptions(specs_url=url, disable_all_logging=True))
        assert not sdk.is_config_spec_ready()
        assert sdk.shutdown().wait(5)
    elif scenario == "batch-report":
        _check_batch_report(url)
    elif scenario.startswith("prefork"):
        _prefork_parent(url, scenario)
    else:
        _check_store_roles(url, scenario.endswith("-batch"))
