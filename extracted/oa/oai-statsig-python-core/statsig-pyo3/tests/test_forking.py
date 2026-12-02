import asyncio

import uvloop
from mock_scrapi import MockScrapi
from pytest_httpserver import HTTPServer
from utils import get_test_data_resource
import os
import sys
import multiprocessing
import time
from statsig_python_core import Statsig, StatsigOptions, StatsigUser
import subprocess


def setup_server(httpserver: HTTPServer):
    mock_scrapi = MockScrapi(httpserver)
    mock_scrapi.stub("/v1/log_event", response='{"success": true}', method="POST")
    dcs_content = get_test_data_resource("eval_proj_dcs.json")
    mock_scrapi.stub(
        "/v2/download_config_specs",
        response=dcs_content,
        method="GET",
    )
    mock_scrapi.stub("/v1/get_id_lists", response="{}", method="POST")

    return mock_scrapi


def test_forking(httpserver: HTTPServer):
    mock_scrapi = setup_server(httpserver)

    specs_url = mock_scrapi.url_for_endpoint("/v2/download_config_specs")
    log_event_url = mock_scrapi.url_for_endpoint("/v1/log_event")
    id_lists_url = mock_scrapi.url_for_endpoint("/v1/get_id_lists")

    command = [
        sys.executable,
        "tests/fork_runner.py",
        specs_url,
        log_event_url,
        id_lists_url,
    ]
    print("Running command: ", command)
    proc = subprocess.Popen(
        command,
        universal_newlines=True,
        env={**os.environ, "RUST_BACKTRACE": "full"},
    )
    try:
        proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        proc.terminate()
        proc.wait()

    assert proc.returncode == 0


def test_forking_inline(httpserver: HTTPServer):
    mock_scrapi = setup_server(httpserver)

    options = StatsigOptions(
        specs_url=mock_scrapi.url_for_endpoint("/v2/download_config_specs"),
        log_event_url=mock_scrapi.url_for_endpoint("/v1/log_event"),
        id_lists_url=mock_scrapi.url_for_endpoint("/v1/get_id_lists"),
        output_log_level="none",
    )
    # Python cannot unregister fork hooks and ignores exceptions raised inside them.
    active = True
    shutdown_ok = initialized = False

    def shutdown():
        nonlocal shutdown_ok
        if not active:
            return
        start = time.monotonic()
        if Statsig.has_shared_instance():
            Statsig.shared().shutdown().wait()
            Statsig.remove_shared()
        shutdown_ok = time.monotonic() - start < 5

    def initialize():
        nonlocal initialized
        if not active or not shutdown_ok:
            return
        start = time.monotonic()
        Statsig.new_shared("secret-forking-test", options).initialize().wait()
        initialized = time.monotonic() - start < 5

    def check_shared():
        assert shutdown_ok, "Shutdown failed or exceeded 5 seconds"
        assert initialized, "Initialization failed or exceeded 5 seconds"
        assert Statsig.has_shared_instance()
        assert Statsig.shared().check_gate(StatsigUser("a-user"), "test_public")

    ctx = multiprocessing.get_context("fork")
    os.register_at_fork(
        before=shutdown,
        after_in_parent=initialize,
        after_in_child=initialize,
    )
    try:
        shutdown()
        initialize()
        check_shared()
        for _ in range(10):
            procs = []
            try:
                for _ in range(2):
                    shutdown_ok = initialized = False
                    p = ctx.Process(target=check_shared)
                    p.start()
                    procs.append(p)
                    check_shared()

                deadline = time.monotonic() + 10
                for p in procs:
                    p.join(max(0, deadline - time.monotonic()))
                    assert p.exitcode is not None, f"{p.name} timed out"
                    assert p.exitcode == 0, f"{p.name} exited with {p.exitcode}"
            finally:
                for p in procs:
                    if p.is_alive():
                        p.kill()
                    p.join()
    finally:
        active = False
        if Statsig.has_shared_instance():
            Statsig.shared().shutdown().wait()
            Statsig.remove_shared()


def test_uvloop_run_forking(httpserver: HTTPServer):
    uvloop.run(_run_parent_process_after_fork(httpserver))

async def _run_parent_process_after_fork(httpserver: HTTPServer):
    mock_scrapi = setup_server(httpserver)
    specs_url = mock_scrapi.url_for_endpoint("/v2/download_config_specs")
    log_event_url = mock_scrapi.url_for_endpoint("/v1/log_event")
    id_lists_url = mock_scrapi.url_for_endpoint("/v1/get_id_lists")
    statsig = Statsig("secret-key", StatsigOptions(specs_url=specs_url, log_event_url=log_event_url, id_lists_url=id_lists_url))
    statsig.log_event(StatsigUser("a-user"), "a_event")
    await asyncio.create_subprocess_exec("sleep", "5")
    statsig.flush_events().wait()
    event = mock_scrapi.get_logged_events()
    assert event[0]['eventName'] == 'a_event'
