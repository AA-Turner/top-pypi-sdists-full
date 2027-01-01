"""Recover from a persisted run and S3 alone. No staging or quarantine directory."""

import io
import shutil
from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.config import Secrets
from lazaret_ml.runs import RunState, RunStore
from lazaret_ml.steps.promote import MARKER, SIGNATURE, run_promote
from lazaret_ml.trust import bucket
from lazaret_ml.trust.bucket import BucketError, PendingUpload, S3Bucket
from lazaret_ml.trust.multipart import Uploads
from lazaret_ml.trust.verify import FileReader, Signer, verify_promoted
from test_multipart import KEY, RUN, Parts
from test_promote import config_for, key, passed_run, sha

__all__ = ["key"]
WEIGHTS = "model/model.safetensors"


class Body(io.BytesIO):
    def read(self, size: int | None = -1) -> bytes:
        assert size is not None and 0 < size <= 1024 * 1024
        return super().read(min(7, size))


class Remote(Parts):
    def __init__(self) -> None:
        super().__init__()
        self.fail_at = 0
        self.reads: list[str] = []
        self.streams: list[Body] = []
        self.bad_read = False

    def get_object(self, **kw: Any) -> dict[str, Body]:
        name = kw["Key"]
        if "IfMatch" in kw:
            assert kw["IfMatch"] == self.etags[name]
        self.reads.append(name)
        stream = Body(b"changed" if self.bad_read else self.objects[name])
        self.streams.append(stream)
        return {"Body": stream}


class Attempt:
    def __init__(self, root: Path, signing_key: Path, stop: str = MARKER):
        self.root = root
        self.config = config_for(root, signing_key)
        self.remote = Remote()
        self.store = RunStore(root / "runs", KEY)
        run = passed_run(root)
        self.run_id = run.run_id
        self.prefix = f"models/org/model/{run.source.commit}/"
        self.store.save(run)
        self.stop = stop
        first = self.retry()
        assert first.promoted is None and first.publication
        self.plan = first.publication
        self.stop = ""
        self.before = self.remote.objects.copy()
        shutil.rmtree(root / "stage")
        shutil.rmtree(root / "quarantine")

    def retry(self, new: bool = False) -> RunState:
        stop = self.stop

        class Interrupt(S3Bucket):
            def put(self, key: str, path: Path, sha256: str) -> None:
                if stop and key.endswith("/" + stop):
                    raise BucketError("interrupted")
                super().put(key, path, sha256)

        run = self.store.load(self.run_id, require_mac=True)
        run_promote(
            run,
            self.config,
            Secrets(),
            self.root / "quarantine",
            self.root / "stage",
            store=self.store,
            new_attempt=new,
            bucket_factory=lambda *_: Interrupt(self.remote, "b", "models/", False),
        )
        self.store.save(run)
        return run

    def verify(self) -> None:
        dest = self.root / self.prefix
        for name, data in self.remote.objects.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        report = verify_promoted(
            dest.as_uri() + "/",
            FileReader(dest),
            Signer(public_key=self.root / "keys/public.pem"),
            self.root / "verified",
        )
        assert report.verified, report.checks
        assert report.run_id == self.run_id


@pytest.fixture(autouse=True)
def small_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bucket, "PART_SIZE", 1024)
    monkeypatch.setattr(bucket, "SINGLE_PUT_MAX", 10)


@pytest.mark.parametrize("legacy", [False, True])
def test_recover_from_s3_only(tmp_path: Path, key: Path, legacy: bool) -> None:
    case = Attempt(tmp_path, key)
    if legacy:
        for proof in case.store.path(case.run_id).parent.glob("s3-*.proof"):
            proof.unlink()
    key.unlink()
    result = case.retry()
    assert result.promoted and result.publication == case.plan
    assert not result.abandoned_publications
    assert bool(case.remote.reads) == legacy
    assert all(s.closed for s in case.remote.streams)
    assert not (tmp_path / "stage" / WEIGHTS).exists()
    assert set(case.remote.objects) - set(case.before) == {case.prefix + MARKER}
    assert all(case.remote.objects[k] == v for k, v in case.before.items())
    case.verify()


@pytest.mark.parametrize("fault", ["size", "checksum", "proof", "missing", "truncated"])
def test_reject_incomplete_or_conflicting_objects(tmp_path: Path, key: Path, fault: str) -> None:
    case = Attempt(tmp_path, key)
    name = case.prefix + WEIGHTS
    remote = case.remote
    proofs = list(case.store.path(case.run_id).parent.glob("s3-*.proof"))
    assert proofs
    if fault == "size":
        remote.objects[name] += b"x"
    elif fault == "checksum":
        remote.checksums[name] = "wrong-1"
    elif fault == "proof":
        for proof in proofs:
            proof.write_bytes(b"changed")
    elif fault == "missing":
        del remote.objects[name]
    else:
        for proof in proofs:
            proof.unlink()
        remote.bad_read = True
    for new in (False, True):
        result = case.retry(new)
        assert not result.promoted and result.publication == case.plan
        assert case.prefix + MARKER not in remote.objects
    assert all(s.closed for s in remote.streams)


def test_explicit_new_attempt_can_fetch_missing_model_bytes(tmp_path: Path, key: Path) -> None:
    case = Attempt(tmp_path, key, stop=SIGNATURE)
    assert not case.retry().promoted
    result = case.retry(new=True)
    assert result.promoted and result.abandoned_publications[0].plan == case.plan
    assert case.prefix + WEIGHTS in case.remote.reads
    assert all(case.remote.objects[k] == v for k, v in case.before.items())
    case.verify()


def test_failed_restore_cannot_replace_the_original(tmp_path: Path) -> None:
    client = Remote()
    client.objects["key"] = b"changed"
    dest = tmp_path / "dest"
    dest.write_bytes(b"original")
    with pytest.raises(BucketError, match="not the planned file"):
        S3Bucket(client, "b", "", False).get("key", dest, sha(b"expected"))
    assert dest.read_bytes() == b"original" and client.streams[0].closed


def test_completion_reply_lost_with_no_local_copy(tmp_path: Path) -> None:
    client = Remote()
    client.fault = "lost"
    (tmp_path / RUN).mkdir()
    source = tmp_path / "file"
    data = b"weight" * 512
    source.write_bytes(data)
    obj = S3Bucket(client, "b", "models/", False)
    obj.uploads = Uploads(RunStore(tmp_path, KEY), RUN, "us-west-2")
    with pytest.raises(PendingUpload, match="TimeoutError"):
        obj.put("file", source, sha(data))
    source.unlink()
    retry = S3Bucket(client, "b", "models/", False)
    retry.uploads = Uploads(RunStore(tmp_path, KEY), RUN, "us-west-2")
    assert retry.has("file", sha(data)) is True
    assert retry.has("file", sha(b"wrong")) is False
    assert not client.reads and not list((tmp_path / RUN).glob("*.jsonl"))


def test_legacy_conditional_read_failure_blocks_publication(
    tmp_path: Path, key: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = Attempt(tmp_path, key)
    for proof in case.store.path(case.run_id).parent.glob("s3-*.proof"):
        proof.unlink()
    calls = []

    def changed(**kw: Any) -> None:
        calls.append(kw)
        raise RuntimeError("object changed")

    monkeypatch.setattr(case.remote, "get_object", changed)
    assert not case.retry().promoted
    assert calls and calls[0]["IfMatch"] == case.remote.etags[calls[0]["Key"]]
    assert case.remote.objects == case.before
