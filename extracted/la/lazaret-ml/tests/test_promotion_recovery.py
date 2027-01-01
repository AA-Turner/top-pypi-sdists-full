"""Stop a publisher without running cleanup, then recover using only saved state."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from lazaret_ml.config import SECRET_NAMES
from lazaret_ml.runs import DECISIONS_FILE, RunStore
from lazaret_ml.steps.promote import MARKER, SIGNATURE
from lazaret_ml.trust.bucket import BucketError, FileBucket
from test_promote import config_for, key, passed_run, sha, target

__all__ = ["key"]

STATE_KEY = "k" * 40
# The child exits during a write or after the object lands, before the CLI's
# finally block can persist the result. The retry runs the unmodified CLI.
CRASH = """
import os, sys
from pathlib import Path
from unittest.mock import patch
from lazaret_ml.cli import app
from lazaret_ml.trust.bucket import FileBucket

point, name = sys.argv[1:3]
del sys.argv[1:3]
put = FileBucket.put
original = Path.open

def interrupt(path, mode="r", *args, **kwargs):
    out = original(path, mode, *args, **kwargs)
    if mode == "xb":
        write = out.write
        def partial(data):
            write(data[:2])
            out.flush()
            os._exit(29)
        out.write = partial
    return out

def crashing_put(self, key, path, sha256):
    if not key.endswith("/" + name):
        return put(self, key, path, sha256)
    if point == "during":
        with patch.object(Path, "open", interrupt):
            put(self, key, path, sha256)
    else:
        put(self, key, path, sha256)
        os._exit(29)

FileBucket.put = crashing_put
app(prog_name="lazaret")
"""


def cli(
    root: Path, *args: str, crash: tuple[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in SECRET_NAMES}
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
    if "promote" in args:
        env["LAZARET_STATE_KEY"] = STATE_KEY
    entry = ["-c", CRASH, *crash] if crash else ["-m", "lazaret_ml"]
    return subprocess.run(  # noqa: S603 - fixed interpreter and test fixtures
        [
            sys.executable,
            *entry,
            "--config",
            "publisher.yaml" if "promote" in args else "missing.yaml",
            "--env-file",
            "missing.env",
            *args,
            "--json",
        ],
        cwd=root,
        env=env,
        text=True,
        capture_output=True,
        timeout=60,
    )


@pytest.mark.parametrize(
    ("point", "name"),
    [("during", "model.safetensors"), ("after", SIGNATURE), ("during", MARKER), ("after", MARKER)],
)
def test_restart_promotion(tmp_path: Path, key: Path, point: str, name: str) -> None:
    config = config_for(tmp_path, key).model_copy(update={"runs_dir": tmp_path / "runs"})
    (tmp_path / "publisher.yaml").write_text(
        config.model_dump_json(exclude_defaults=True), encoding="utf8"
    )
    store = RunStore(config.runs_dir, STATE_KEY)
    run = passed_run(tmp_path)
    folder = store.save(run).parent
    (tmp_path / "quarantine").rename(folder / "quarantine")
    publish = ("promote", run.run_id)
    stopped = cli(tmp_path, *publish, crash=(point, name))
    assert stopped.returncode == 29, stopped.stdout + stopped.stderr
    saved = store.load(run.run_id, require_mac=True)
    plan = saved.publication
    assert plan and saved.promoted is None
    dest = target(tmp_path)
    if point == "during":
        assert not (dest / next(k for k in plan.order if k.endswith(name))).exists()
        assert not (dest / MARKER).exists()
    verify = ("verify", dest.as_uri() + "/", "--public-key", str(key.parent / "public.pem"), "--to")
    complete = point == "after" and name == MARKER
    before = cli(tmp_path, *verify, "before")
    assert before.returncode == (0 if complete else 1), before.stdout + before.stderr
    assert json.loads(before.stdout)["verified"] is complete
    retry = cli(tmp_path, *publish)
    assert retry.returncode == 0, retry.stderr or json.loads(retry.stdout)["steps"][-1]
    finished = store.load(run.run_id, require_mac=True)
    assert finished.promoted and finished.publication == plan
    assert finished.promoted.manifest_sha256 == plan.objects["model/lazaret.cdx.json"]
    assert {
        p.relative_to(dest).as_posix(): sha(p.read_bytes()) for p in dest.rglob("*") if p.is_file()
    } == plan.objects
    log = (folder / DECISIONS_FILE).read_text(encoding="utf8").splitlines()
    assert [json.loads(line)["kind"] for line in log] == ["reserve", "published"]
    after = cli(tmp_path, *verify, "after")
    assert after.returncode == 0, after.stdout + after.stderr
    assert json.loads(after.stdout)["verified"] is True


def test_changed_input_leaves_the_name_available(tmp_path: Path) -> None:
    root = tmp_path / "bucket"
    bucket = FileBucket(root)
    source = tmp_path / "source"
    source.write_bytes(b"changed")
    expected = sha(b"original")
    with pytest.raises(BucketError, match="changed while"):
        bucket.put("commit/model", source, expected)
    assert not any(p.is_file() for p in root.rglob("*"))
    source.write_bytes(b"original")
    bucket.put("commit/model", source, expected)
    assert bucket.has("commit/model", expected)


def test_flush_failure_does_not_publish_a_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "bucket"
    source = tmp_path / "marker"
    source.write_bytes(b"marker")

    def fail(fd: int) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(BucketError, match="disk full"):
        FileBucket(root).put("commit/" + MARKER, source, sha(b"marker"))
    assert not any(p.is_file() for p in root.rglob("*"))
