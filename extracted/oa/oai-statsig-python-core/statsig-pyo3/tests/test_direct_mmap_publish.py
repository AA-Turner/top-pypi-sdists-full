import os
import socket
import subprocess
import sys
import time
from concurrent.futures import Future
from pathlib import Path

import pytest
from statsig_python_core import Statsig


def test_publish_reports_rejected_response(httpserver, tmp_path, monkeypatch):
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.setenv("STATSIG_ENABLE_MMAP_V3_WRITE", "1")
    path = "/v2/download_config_specs"
    httpserver.expect_oneshot_request(path).respond_with_json({"has_updates": False})

    # The writer refuses to publish from a process with an interned preload.
    subprocess.run(
        [sys.executable, __file__, "rejected", httpserver.url_for(path)],
        check=True,
        timeout=10,
    )
    assert [request.path for request, _ in httpserver.log] == [path]


@pytest.mark.parametrize("flag", [None, "0", "true"])
def test_disabled_publish_does_not_start_runtime(tmp_path, monkeypatch, flag):
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.delenv("STATSIG_DISABLE_MMAP_V2_WRITE", raising=False)
    if flag is None:
        monkeypatch.delenv("STATSIG_ENABLE_MMAP_V3_WRITE", raising=False)
    else:
        monkeypatch.setenv("STATSIG_ENABLE_MMAP_V3_WRITE", flag)
    subprocess.run([sys.executable, __file__, "disabled"], check=True, timeout=5)


def _check_disabled_publish():
    tasks = Path("/proc/self/task")
    before = set(tasks.iterdir()) if tasks.is_dir() else None
    future = Statsig.publish_mmap_specs("secret-disabled", "http://127.0.0.1:1")
    assert isinstance(future, Future)
    with pytest.raises(RuntimeError, match="^InvalidOperation$"):
        future.result(timeout=2)
    if before is not None:
        assert set(tasks.iterdir()) == before


@pytest.mark.skipif(not hasattr(os, "fork"), reason="requires fork")
def test_interrupted_publish_resolves_future(tmp_path):
    subprocess.run(
        [sys.executable, __file__, "holder"],
        env={
            **os.environ,
            "TMPDIR": str(tmp_path),
            "STATSIG_ENABLE_MMAP_V3_WRITE": "1",
        },
        check=True,
        timeout=15,
    )


def _fork_and_check(future):
    assert not future.cancel()
    pid = os.fork()
    if pid == 0:
        os._exit(0)
    assert os.waitpid(pid, 0)[1] == 0
    with pytest.raises(RuntimeError, match="^PublicationInterrupted$"):
        future.result(timeout=2)


def _fork_waiting_for_key_lock(url):
    future = Statsig.publish_mmap_specs("secret-interrupted", url)
    deadline = time.monotonic() + 5
    while not any(
        fd.resolve().name.endswith("_interned_store.lock")
        for fd in Path("/proc/self/fd").iterdir()
    ):
        assert time.monotonic() < deadline, "publisher never opened the key lock"
        time.sleep(0.01)
    _fork_and_check(future)


if __name__ == "__main__":
    if sys.argv[1] == "rejected":
        future = Statsig.publish_mmap_specs("secret-publish-error", sys.argv[2])
        assert isinstance(future, Future)
        with pytest.raises(RuntimeError, match="^InvalidOperation$"):
            future.result(timeout=5)
        sys.exit(0)
    if sys.argv[1] == "disabled":
        _check_disabled_publish()
        sys.exit(0)
    if sys.argv[1] == "contender":
        _fork_waiting_for_key_lock(sys.argv[2])
        sys.exit(0)

    with socket.create_server(("127.0.0.1", 0)) as server:
        server.settimeout(5)
        port = server.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        future = Statsig.publish_mmap_specs("secret-interrupted", url)
        # The request arrives after this publisher acquires the key lock.
        connection, _ = server.accept()
        with connection:
            if sys.platform.startswith("linux"):
                subprocess.run(
                    [sys.executable, __file__, "contender", url], check=True, timeout=8
                )
            _fork_and_check(future)
