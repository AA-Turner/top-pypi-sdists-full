"""Protect cached bases while the remote builder prepares their overlays."""

import importlib.util
from pathlib import Path


def test_cleanup_preserves_incomplete_builds_and_removes_bases_first(tmp_path, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "deploy/sg-builder-maintenance.py"
    spec = importlib.util.spec_from_file_location("builder_maintenance", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "STATE", tmp_path / "cleanup.json")
    monkeypatch.setattr(module.os.path, "ismount", lambda path: True)
    active, completed, publishing = "a" * 32, "b" * 32, "c" * 32

    def row(repo, tag="v1", image="image"):
        return {"Repository": repo, "Tag": tag, "ID": image,
                "CreatedAt": "2020-01-01 00:00:00 +0000 UTC"}

    # Docker normally lists newer overlays before their bases.
    images = [row("cf-env-" + completed, image="finished"),
              row("registry/cosmosforge/cf-review-user", completed, "finished"),
              row("cf-env-" + publishing), row("cf-base-" + publishing),
              row("cf-base-" + completed), row("cf-base-" + active)]
    monkeypatch.setattr(module, "rows", lambda *args: images)
    removed = []

    def docker(*args, **kwargs):
        if args[0] == "info":
            return "/mnt/hot/cosmosforge-docker"
        if args[:2] == ("image", "rm"):
            removed.append(args[2])
        return ""

    monkeypatch.setattr(module, "docker", docker)
    module.cleanup()
    assert "cf-base-" + active + ":v1" not in removed
    assert "cf-env-" + publishing + ":v1" not in removed
    assert "cf-base-" + publishing + ":v1" in removed
    base = "cf-base-" + completed + ":v1"
    overlay = "cf-env-" + completed + ":v1"
    assert removed.index(base) < removed.index(overlay)
    assert "registry/cosmosforge/cf-review-user:" + completed in removed


def test_pressure_gc_requires_published_unlocked_unchanged_images(tmp_path, monkeypatch):
    import fcntl
    import json
    from types import SimpleNamespace

    source = Path(__file__).resolve().parents[2] / "deploy/maintenance/pressure-gc.py"
    spec = importlib.util.spec_from_file_location("pressure", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    removed = []
    def run(args, **kw):
        if "rm" in args:
            assert "--force" not in args and kw["pass_fds"]
            removed.append(args[-1])
        return SimpleNamespace(returncode=0, stdout="current\n")
    monkeypatch.setattr(module.subprocess, "run", run)
    key = "b" * 32
    tag = f"cf-env-{key}:v1"
    def release(image="current"):
        return module.release(tmp_path, key, {tag: image}, {"vpc/repo"})
    assert not release()
    record = tmp_path / (key + ".json")
    record.write_text(json.dumps({"local": tag, "remote": "unrelated"}))
    assert not release()
    record.write_text(json.dumps({"local": tag, "remote": "vpc/repo:" + key}))
    with (tmp_path / (key + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert not release()
    assert not release("replaced")
    assert not removed and release() and removed == [tag]
