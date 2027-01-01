import fcntl

from cosmosforge.core.images import registry


def test_busy_registry_push_slot_does_not_block_the_next_slot(tmp_path, monkeypatch):
    helpers = []
    for name in ("first", "second"):
        directory = tmp_path / name
        directory.mkdir()
        helpers.append(directory / "acr.sh")
    calls = []
    monkeypatch.setattr(registry, "push", lambda *args, **kwargs: calls.append(args[:3]))
    config = {
        "owners": {"alice": {"prefix": "examples/alice"}},
        "pull": "registry.internal",
        "publish_helpers": [str(path) for path in helpers],
    }
    with helpers[0].with_name("push.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        result = registry.publish("local:v1", "attempt", "alice", config, tmp_path)
    assert calls == [(str(helpers[1]), "local:v1", "examples/alice:attempt")]
    assert result == "registry.internal/examples/alice:attempt"
    assert "Starting registry push via second" in (tmp_path / "push.log").read_text()


def test_interrupted_push_releases_its_slot_before_retry(tmp_path, monkeypatch):
    helper = tmp_path / "acr.sh"
    calls = []

    def push(*args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            raise registry.RegistryPushInterrupted("interrupted")

    def wait(seconds):
        assert seconds == 5
        with helper.with_name("push.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

    monkeypatch.setattr(registry, "push", push)
    monkeypatch.setattr(registry, "sleep", wait)
    config = {
        "owners": {"alice": {"prefix": "examples/alice"}},
        "pull": "registry.internal",
        "publish_helper": str(helper),
    }
    assert registry.publish("local:v1", "attempt", "alice", config, tmp_path) == (
        "registry.internal/examples/alice:attempt"
    )
    assert len(calls) == 2
