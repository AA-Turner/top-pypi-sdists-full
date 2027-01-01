import os
import sys

import pytest

from cosmosforge import config
from cosmosforge.core.images.remote import telemetry
from cosmosforge.core.images.remote.pull_progress import docker_pull
from cosmosforge.monitor.builds import BuildMonitor, ingress_counter
from cosmosforge.monitor.builds.progress import parse


def test_buildkit_and_package_steps():
    progress, counts, totals = parse([
        "#2 [internal] load build context",
        "#2 transferring context: 44MB",
        "#5 [agent 2/7] FROM ubuntu:24.04",
        "#5 sha256:123456789abc 3.2MB / 31.1MB 2.5s",
    ], "Building image")
    assert progress == {"step": "Step 2/7 · FROM", "action": "Downloading layers", "package": None}
    assert list(counts.values()) == [3_200_000]
    assert list(totals.values()) == [31_100_000]
    lines = [
        "#7 [3/7] RUN PIP_TOKEN=secret pip install foo",
        "#7 0.123 Downloading numpy-2.3.1.whl (12.0 MB)",
        "#7 1.123 12.0/12.0 MB 3.2 MiB/s",
    ]
    progress, _, _ = parse(lines, "Building image")
    assert progress["step"] == "Step 3/7 · RUN"
    assert progress["package"] == "numpy-2.3.1.whl"
    assert "secret" not in repr(progress)


def test_worker_marker_and_monitor(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setenv("COSMOSFORGE_BUILD_RUN", "run-example")
    monkeypatch.setenv("COSMOSFORGE_BUILD_JOB", "@trial-0-0")
    runs = tmp_path / "runs"
    runs.mkdir()
    log = runs / "pull.log"
    log.write_text("111111111111: Downloading 100 MB/100 MB\n")
    monitor = BuildMonitor(runs, tmp_path / "history.sqlite3")
    monkeypatch.setattr("cosmosforge.monitor.builds.ingress_counter", lambda: {"eth0": 5})
    times = iter([1_800_000_000, 1_800_000_015, 1_800_000_030])
    monkeypatch.setattr("cosmosforge.monitor.builds.time.time", lambda: next(times))
    # The worker uses its independently imported clock.
    with telemetry.track("agent", "ubuntu:24.04", {"pool": "sg", "index": 2, "limit": 4}):
        with telemetry.phase("Pulling image", log):
            with log.open("a") as stream:
                stream.write("222222222222: Downloading [===> ] 5 MiB/30 MiB\n")
            os.utime(log, (1_800_000_000, 1_800_000_000))
            first = monitor.sample()
            row = first["rows"][0]
            assert row["slot"]["index"] == 2
            assert row["job"] == "@trial-0-0"
            assert row["step"] == "Layer 222222222222"
            assert row["downloaded_bytes"] == 5 * 2**20
            assert first["download_bps"] is None
            with log.open("a") as stream:
                stream.write("222222222222: Downloading [======> ] 20 MiB/30 MiB\n")
            os.utime(log, (1_800_000_015, 1_800_000_015))
            second = monitor.sample()
            assert second["measured"] == 1
            assert second["download_bps"] == 2**20
            assert second["ingress_bps"] == 0
    third = monitor.sample()
    assert third["rows"] == []
    assert third["download_bps"] == 0
    assert len(third["series"]) == 3


def test_network_counts_only_default_route(tmp_path):
    routes, interfaces = tmp_path / "routes", tmp_path / "net"
    routes.write_text("Iface Destination Gateway Flags\neth0 00000000 A 0003\ndocker0 00000100 A 0001\n")
    interfaces.write_text(" eth0: 10240 1 0\n docker0: 4096 1 0\n")
    assert ingress_counter(interfaces, routes) == {"eth0": 10240}


def test_pull_pty_progress_and_status(tmp_path):
    log = tmp_path / "pull.log"
    script = (
        "import os,sys; assert os.isatty(1); "
        "print('\\x1b[1A\\x1b[2K0123456789ab: Downloading [=> ] 15MB/30MB', flush=True); sys.exit(13)"
    )
    with log.open("ab") as stream:
        proc = docker_pull([sys.executable, "-c", script], stream, env=None, timeout=10)
    assert proc.returncode == 13
    assert log.read_text() == "0123456789ab: Downloading [=> ] 15MB/30MB\n"


def test_marker_is_cleaned_up_after_error(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setenv("COSMOSFORGE_BUILD_RUN", "run-example")
    with pytest.raises(RuntimeError), telemetry.track(), telemetry.phase("Building image"):
        raise RuntimeError("failed")
    assert not list((tmp_path / "image-cache" / "activity").iterdir())


def test_download_coverage_retains_gaps_and_distinguishes_zero(tmp_path, monkeypatch):
    import sqlite3

    db = tmp_path / "history.sqlite3"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE build_download_samples (stamp REAL PRIMARY KEY, download_bps INTEGER, ingress_bps INTEGER)")
        conn.execute("INSERT INTO build_download_samples VALUES (1000,0,42)")
    monitor = BuildMonitor(tmp_path, db)
    monkeypatch.setattr("cosmosforge.monitor.builds.ingress_counter", lambda: {"eth0": 12})
    times = iter([1015, 1030, 1045])
    monkeypatch.setattr("cosmosforge.monitor.builds.time.time", lambda: next(times))
    rows = [{"phase": "Pulling image"}, {"phase": "Building image"}, {"phase": "Waiting for build slot"}]
    monkeypatch.setattr(monitor, "_rows", lambda now: (rows, False))
    monitor.sample()
    rows[0]["download_bps"] = 0
    monitor.sample()
    rows.clear()
    old, missing, zero, idle = monitor.sample()["series"]
    assert old["measured"] is None and old["ingress_bps"] == 42
    assert missing["download_bps"] is None and missing["eligible"] == 2 and missing["waiting"] == 1
    assert zero["download_bps"] == 0 and zero["measured"] == 1
    assert idle["eligible"] == 0 and idle["active"] == 0

def test_package_peak_survives_install_without_replay(tmp_path, monkeypatch):
    from cosmosforge.monitor import builds

    log = tmp_path / "build.log"
    log.write_text("#7 [3/7] RUN pip install foo\n#7 1.0 12/12 MB 3.2 MiB/s\n"
                   "#7 2.0 1/1 MB 500 kB/s\n#7 3.0 Installing packages\n#7 DONE 4s\n")
    monitor = BuildMonitor(tmp_path)
    now = log.stat().st_mtime

    def sample():
        marker = dict(id="test", phase="Building image")
        seen = {}
        monitor._log_progress(marker, dict(log=str(log), phase_at=now, offset=0), now, seen)
        monitor.previous = seen
        return marker

    first = sample()
    assert first["package_peak_bps"] == round(3.2 * 2**20)
    assert "download_bps" not in first
    with monkeypatch.context() as patch:
        patch.setattr(builds, "log_tail", lambda *args: pytest.fail("unchanged log reread"))
        assert "package_peak_bps" not in sample()
    with log.open("a") as stream:
        stream.write("#8 [4/7] RUN apt install foo\n")
    assert "package_peak_bps" not in sample()
    with log.open("a") as stream:
        stream.write("#8 5.0 Fetched 10 MB in 5s (2 MB/s)\n")
    assert sample()["package_peak_bps"] == 2_000_000


def test_disk_capacity_and_cache_ready_are_independent_of_old_workers(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cosmosforge.monitor.builds import capacity

    path = tmp_path / "settings.json"
    path.write_text('{"build":{"max_concurrent_builds":16,"local_disk_reserve_gib":108}}')
    for kind in ("REVIEW", "ROLLOUT"):
        monkeypatch.setenv(f"COSMOSFORGE_MONITOR_{kind}_CONFIG", str(path))
    monkeypatch.setattr(capacity.shutil, "disk_usage", lambda _: SimpleNamespace(free=130 * 2**30))
    key = "a" * 32
    (tmp_path / (key + ".json")).write_text('{"remote":"test"}')
    waiting = dict(phase="Waiting for build slot", phase_at=10, image=f"cf-base-{key}:v1")
    capacity.annotate(waiting, 0, tmp_path)
    local = dict(phase="Building image", slot=dict(pool="local", limit=12))
    sg = dict(phase="Publishing to registry", builder="Singapore", slot=dict(pool="remote", limit=3))
    result = capacity.capacity_sample([waiting, local, sg], 710, False)
    assert (result["local_slots"], result["local_allowed"], result["local_limit"]) == (1, 7, 16)
    assert result["full_capacity_gib"] == 156
    assert (result["cache_ready"], result["oldest_wait"]) == (1, 700)
    assert (result["sg_slots"], result["sg_limit"]) == (1, 3)
    path.write_text("{}")
    assert "local_allowed" not in capacity.capacity_sample([], 710, False)
