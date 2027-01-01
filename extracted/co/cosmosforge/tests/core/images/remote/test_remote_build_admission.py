import multiprocessing
import fcntl
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

from cosmosforge import config
from cosmosforge.core.images.remote.admission import build_slot


def _prepare(args):
    root, job, state, guard, env = args
    config.SERVER_ROOT = Path(root)
    with build_slot(env, 4):
        with guard:
            state.active += 1
            state.peak = max(state.peak, state.active)
        time.sleep(0.005)
        with guard:
            state.active -= 1
    return job


@pytest.mark.parametrize("env", [None, {"DOCKER_HOST": "unix:///shared-builder.sock"}])
def test_100_reviews_and_100_rollouts_share_four_build_slots(tmp_path, env):
    jobs = [(kind, index) for kind in ("oracle-nop", "rollout") for index in range(100)]
    with multiprocessing.Manager() as manager:
        state = manager.Namespace()
        state.active = state.peak = 0
        guard = manager.Lock()
        with ProcessPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(_prepare, [(str(tmp_path), job, state, guard, env) for job in jobs]))
        assert results == jobs
        assert 1 < state.peak <= 4
        assert state.active == 0


def _hold(root, ready):
    config.SERVER_ROOT = Path(root)
    with build_slot({"DOCKER_HOST": "unix:///shared-builder.sock"}, 1):
        ready.send(True)
        time.sleep(60)


def test_killed_attempt_releases_capacity(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    reader, writer = multiprocessing.Pipe()
    process = multiprocessing.Process(target=_hold, args=(str(tmp_path), writer))
    process.start()
    try:
        assert reader.poll(5) and reader.recv()
    finally:
        process.kill()
        process.join(timeout=5)
    started = time.monotonic()
    with build_slot({"DOCKER_HOST": "unix:///shared-builder.sock"}, 1):
        assert time.monotonic() - started < 1


def test_killing_waiting_attempt_does_not_block_remaining_queue(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    reader, writer = multiprocessing.Pipe()
    process = multiprocessing.Process(target=_hold, args=(str(tmp_path), writer))
    with build_slot({"DOCKER_HOST": "unix:///shared-builder.sock"}, 1):
        process.start()
        try:
            entrance = next(tmp_path.glob("image-cache/build-slots/*/entrance.lock"))
            deadline = time.monotonic() + 5
            with entrance.open("a") as lock:
                while True:
                    try:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        break
                    fcntl.flock(lock, fcntl.LOCK_UN)
                    assert time.monotonic() < deadline
                    time.sleep(.01)
            assert not reader.poll(.05), "waiter must not exceed occupied capacity"
        finally:
            process.kill()
            process.join(timeout=5)
    # A separate process proves neither the queue entrance nor the slot leaked.
    reader, writer = multiprocessing.Pipe()
    replacement = multiprocessing.Process(target=_hold, args=(str(tmp_path), writer))
    replacement.start()
    try:
        assert reader.poll(5) and reader.recv()
    finally:
        replacement.kill()
        replacement.join(timeout=5)


@pytest.mark.parametrize("limit", [0, -1, True, 33, "4"])
def test_invalid_build_capacity_is_rejected(limit):
    with pytest.raises(ValueError, match="max_concurrent_builds"):
        with build_slot({"DOCKER_HOST": "unix:///builder.sock"}, limit):
            pytest.fail("invalid capacity admitted")


def test_local_disk_pressure_counts_high_slots_and_recovers(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from cosmosforge.core.images.remote import admission

    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    free = SimpleNamespace(free=103 << 30)
    monkeypatch.setattr(admission.shutil, "disk_usage", lambda root: free)
    with build_slot(None, 4, disk_floor_gb=100) as first:
        assert first == {"pool": "local", "index": 4, "limit": 1}
        waits = []
        def replenish(delay):
            waits.append(delay)
            free.free = 106 << 30
        monkeypatch.setattr(admission, "sleep", replenish)
        with build_slot(None, 4, disk_floor_gb=100) as other:
            assert other["index"] != 4 and other["limit"] == 2
            assert waits == [0.5]
        free.free = 99 << 30
        assert admission._local_capacity(4, 100) == 0
    with build_slot(None, 4, pipeline=True) as pool:
        assert pool["limit"] == 8 and pool["pool"] == "local-pipeline"


@pytest.fixture
def paired_task(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    root = tmp_path / "task"
    for name in ("environment", "tests"):
        (root / name).mkdir(parents=True)
        (root / name / "Dockerfile").write_text("FROM python:3.12-slim\n")
    (root / "task.toml").write_text(
        'schema_version = "1.4"\n[environment]\n[verifier]\nenvironment_mode = "separate"\n'
        '[verifier.environment]\nnetwork_mode = "no-network"\n')
    (root / "instruction.md").write_text("Test")
    (root / "tests/test.sh").write_text("exit 0")
    guard = tmp_path / "guard"
    guard.touch()
    cfg = {"registry": {"owners": {"user": {"prefix": "test"}}, "push": "test"},
           "build": {"network_guard": str(guard), "max_concurrent_builds": 2}}
    return root, cfg


def test_task_keeps_one_permit_across_roles_but_releases_docker_before_push(tmp_path, monkeypatch, paired_task):
    from contextlib import contextmanager
    from cosmosforge.core.images import tasks

    root, cfg = paired_task
    events = []

    @contextmanager
    def slot(env, limit, *, pipeline=False, **kwargs):
        name = "task" if pipeline else "build"
        events.append("+" + name)
        try:
            yield None
        finally:
            events.append("-" + name)

    def publish(image, identity, owner, registry, work, **kwargs):
        events.append(work.name)
        return "test:" + identity

    monkeypatch.setattr(tasks, "build_slot", slot)
    monkeypatch.setattr(tasks.builder, "cached", lambda image: True)
    monkeypatch.setattr(tasks, "publish", publish)
    first = tasks.prepare(cfg, "user", root, tmp_path / "cold")
    assert events == ["+task", "+build", "-build", "agent", "+build", "-build", "verifier", "-task"]
    events.clear()
    assert tasks.prepare(cfg, "user", root, tmp_path / "warm") == first
    assert not events


def test_only_one_waiter_per_run_enters_shared_pipeline_queue(tmp_path, monkeypatch):
    from cosmosforge.core.images.remote import admission
    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    monkeypatch.setenv("COSMOSFORGE_BUILD_RUN", "run-batch")
    original = admission._acquire_slot

    def acquire(directory, *args):
        with (directory / "turn-run-batch.lock").open("a") as handle:
            with pytest.raises(BlockingIOError):
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return original(directory, *args)

    monkeypatch.setattr(admission, "_acquire_slot", acquire)
    with build_slot(None, 1, pipeline=True) as first:
        # Holding a permit does not retain the per-run gate.
        with build_slot(None, 1, pipeline=True) as second:
            assert first["index"] != second["index"]

@pytest.mark.parametrize("failure", [None, "agent", "verifier"])
def test_local_push_overlaps_verifier_and_joins(tmp_path, monkeypatch, paired_task, failure):
    from threading import Event
    from cosmosforge.core.images import tasks

    root, cfg = paired_task
    cfg["registry"]["publish_helpers"] = ["mock"]
    cfg["build"]["max_concurrent_builds"] = 1
    started, building, finished = Event(), Event(), Event()
    calls = []
    output = tmp_path / "first"

    def cached(image):
        calls.append(image)
        if len(calls) == 2:
            assert started.wait(5)
            assert not finished.is_set()
            building.set()
            if failure == "verifier":
                raise RuntimeError("verifier")
        return True

    def publish(image, identity, owner, registry, work, **kwargs):
        if work.name == "agent":
            started.set()
            assert building.wait(5)
            assert not (output / "images.json").exists()
            with (tmp_path / "image-cache" / (identity + ".lock")).open("a") as lock:
                with pytest.raises(BlockingIOError):
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finished.set()
            if failure == "agent":
                raise RuntimeError("agent")
        else:
            assert finished.is_set()
        return work.name

    monkeypatch.setattr(tasks.builder, "cached", cached)
    monkeypatch.setattr(tasks, "publish", publish)
    expected_calls = {None: 2, "agent": 4, "verifier": 3}[failure]
    if failure:
        with pytest.raises(RuntimeError, match=failure):
            tasks.prepare(cfg, "user", root, output)
        assert finished.is_set()
        assert not (output / "images.json").exists()
        assert len(list((tmp_path / "image-cache").glob("*.json"))) == int(failure == "verifier")
        failure = None
    result = tasks.prepare(cfg, "user", root, tmp_path / "retry" if finished.is_set() else output)
    assert result["agent"] == "agent" and result["verifier"] == "verifier"
    assert len(calls) == expected_calls


def test_paired_slots_prefer_waiting_verifier_and_lend_idle_slots(tmp_path, monkeypatch):
    from contextlib import ExitStack
    from cosmosforge.core.images.remote import admission

    monkeypatch.setattr(config, "SERVER_ROOT", tmp_path)
    directory = tmp_path / "image-cache/build-slots/local"
    with ExitStack() as stack:
        for _ in range(12):
            stack.enter_context(build_slot(None, 12, role="agent"))
    with (directory / "verifier.queue").open("a") as peer:
        fcntl.flock(peer, fcntl.LOCK_EX)
        def yield_to_verifier(delay):
            fcntl.flock(peer, fcntl.LOCK_UN)
            raise InterruptedError()
        monkeypatch.setattr(admission, "sleep", yield_to_verifier)
        with pytest.raises(InterruptedError), build_slot(None, 12, role="agent"):
            pytest.fail("agent bypassed waiting verifier")
    with build_slot(None, 12, role="verifier"):
        with build_slot(None, 12, role="agent"):
            with build_slot(None, 12, role="agent"):
                pass


@pytest.mark.parametrize("gate", ["run", "entrance", "capacity"])
def test_published_image_skips_busy_pipeline(tmp_path, monkeypatch, gate):
    from contextlib import ExitStack
    import fcntl
    from cosmosforge.core.images.remote import admission

    monkeypatch.setattr(admission.config, "SERVER_ROOT", tmp_path)
    monkeypatch.setenv("COSMOSFORGE_BUILD_RUN", "run-abc")
    directory = tmp_path / "image-cache/build-slots/local-pipeline"
    directory.mkdir(parents=True)
    record = tmp_path / "image.json"
    with ExitStack() as locks:
        names = {"run": ["turn-run-abc.lock"], "entrance": ["entrance.lock"],
                 "capacity": ["0.lock", "1.lock"]}[gate]
        for name in names:
            held = locks.enter_context((directory / name).open("a"))
            fcntl.flock(held, fcntl.LOCK_EX)
        def publish(_):
            assert not record.exists()
            record.write_text('{"remote":"registry/ready"}')
        monkeypatch.setattr(admission, "sleep", publish)
        with pytest.raises(admission.ImagePublished):
            with admission.build_slot(None, 1, pipeline=True, published=record):
                pytest.fail("cache hit consumed a task permit")
    with admission.build_slot(None, 1, pipeline=True) as slot:
        assert slot["index"] == 1
