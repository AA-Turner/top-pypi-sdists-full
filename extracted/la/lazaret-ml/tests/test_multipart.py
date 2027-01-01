"""Persistent AWS upload receipts. Small chunks stand in for 64 MiB parts."""

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.config import Secrets
from lazaret_ml.runs import RunStore
from lazaret_ml.steps.promote import run_promote
from lazaret_ml.trust import bucket
from lazaret_ml.trust.bucket import BucketError, PendingUpload, S3Bucket
from lazaret_ml.trust.multipart import Uploads
from test_promote import FakeS3, b64sha, config_for, error, key, passed_run, sha

__all__ = ["key"]
KEY = "k" * 40
DATA = b"abcdefghijk"
RUN = "20261219T110000Z-01234567"


class Parts(FakeS3):
    def __init__(self) -> None:
        super().__init__()
        self.sent: list[int] = []
        self.uploads = 0
        self.fail_at = 3
        self.pages: list[int] = []
        self.fault = ""
        self.remote: dict[int, bytes] = {}

    def create_multipart_upload(self, **kw: Any) -> dict[str, str]:
        self.uploads += 1
        self.remote.clear()
        return {"UploadId": f"upload-{self.uploads}"}

    def upload_part(self, **kw: Any) -> dict[str, str]:
        n = kw["PartNumber"]
        assert kw["UploadId"] == f"upload-{self.uploads}"
        assert b64sha(kw["Body"]) == kw["ChecksumSHA256"]
        self.sent.append(n)
        self.remote[n] = kw["Body"]
        if n == self.fail_at:
            self.fail_at = 0
            raise TimeoutError
        return {"ETag": f"e{n}"}

    def list_parts(self, **kw: Any) -> dict[str, Any]:
        assert kw["UploadId"] == f"upload-{self.uploads}"
        if self.fault in {"NoSuchUpload", "AccessDenied"}:
            raise error(self.fault)
        marker = kw.get("PartNumberMarker", 0)
        self.pages.append(marker)
        numbers = [i for i in sorted(self.remote) if i > marker]
        if not numbers:
            return {}
        n = numbers[0]
        part = {
            "PartNumber": n,
            "Size": len(self.remote[n]),
            "ChecksumSHA256": b64sha(self.remote[n]),
            "ETag": f"e{n}",
        }
        if n == 1 and self.fault in {"ETag", "Size", "ChecksumSHA256"}:
            part.pop(self.fault)
        return {"Parts": [part], "IsTruncated": len(numbers) > 1, "NextPartNumberMarker": n}

    def complete_multipart_upload(self, **kw: Any) -> dict[str, str]:
        assert kw["IfNoneMatch"] == "*"
        self.parts = []
        for n, p in enumerate(kw["MultipartUpload"]["Parts"], 1):
            assert p == {"PartNumber": n, "ChecksumSHA256": b64sha(self.remote[n]), "ETag": f"e{n}"}
            self.parts.append(self.remote[n])
        result = super().complete_multipart_upload(**kw)
        if self.fault == "lost":
            raise TimeoutError
        return result


@pytest.fixture
def source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(bucket, "PART_SIZE", 3)
    monkeypatch.setattr(bucket, "SINGLE_PUT_MAX", 4)
    path = tmp_path / "weights"
    path.write_bytes(DATA)
    (tmp_path / RUN).mkdir()
    return path


def uploader(source: Path, client: Parts) -> S3Bucket:
    obj = S3Bucket(client, "b", "models/", False)
    obj.uploads = Uploads(RunStore(source.parent, KEY), RUN, "us-west-2")
    return obj


def interrupted(source: Path) -> Parts:
    client = Parts()
    with pytest.raises(PendingUpload):
        uploader(source, client).put("file", source, sha(DATA))
    assert not client.objects
    assert client.sent == [1, 2, 3]
    client.sent.clear()
    return client


def journal(source: Path) -> Path:
    [path] = (source.parent / RUN).glob("s3-*.jsonl")
    return path


@pytest.mark.parametrize("fault", ["", "ETag", "Size", "ChecksumSHA256", "different", "missing"])
def test_resume_verifies_every_part(source: Path, fault: str) -> None:
    client = interrupted(source)
    if fault == "different":
        client.remote[1] = b"xyz"
    elif fault == "missing":
        del client.remote[1]
    else:
        client.fault = fault
    path = journal(source)
    with path.open("ab") as f:
        f.write(b"torn append")
    uploader(source, client).put("file", source, sha(DATA))
    assert client.sent == ([1, 3, 4] if fault else [3, 4])
    assert client.uploads == 1 and len(client.pages) >= 2
    assert client.objects["models/file"] == DATA
    assert not path.exists()


def test_expired_upload_vs_outage(source: Path) -> None:
    client = interrupted(source)
    client.fault = "AccessDenied"
    with pytest.raises(PendingUpload, match="AccessDenied"):
        uploader(source, client).put("file", source, sha(DATA))
    assert client.uploads == 1 and not client.sent
    client.fault = "NoSuchUpload"
    uploader(source, client).put("file", source, sha(DATA))
    assert client.uploads == 2 and client.sent == [1, 2, 3, 4]


@pytest.mark.parametrize("change", ["receipt", "bucket", "digest", "state-key"])
def test_mismatched_checkpoint_is_refused(source: Path, change: str) -> None:
    client = interrupted(source)
    obj = uploader(source, client)
    digest = sha(DATA)
    if change == "receipt":
        path = journal(source)
        path.write_bytes(path.read_bytes().replace(b"e1", b"xx"))
    elif change == "bucket":
        obj.bucket = "other"
    elif change == "digest":
        digest = sha(b"other")
    else:
        obj.uploads = Uploads(RunStore(source.parent, "z" * 40), RUN, "us-west-2")
    with pytest.raises(PendingUpload, match="checkpoint"):
        obj.put("file", source, digest)
    assert not client.pages and not client.sent and client.uploads == 1


def test_changed_source_aborts_own_upload(source: Path) -> None:
    client = interrupted(source)
    source.write_bytes(b"xyz" + DATA[3:])
    path = journal(source)
    with pytest.raises(BucketError, match="changed after"):
        uploader(source, client).put("file", source, sha(DATA))
    assert not client.objects and not path.exists()
    assert client.calls[-1][0] == "abort_multipart_upload"


def test_second_publisher_leaves_checkpoint_untouched(source: Path) -> None:
    client = interrupted(source)
    obj = uploader(source, client)
    path = journal(source)
    saved = path.read_bytes()
    assert obj.uploads
    with (
        obj.uploads.locked("b", "models/file", sha(DATA), 3),
        pytest.raises(PendingUpload, match="locked"),
    ):
        uploader(source, client).put("file", source, sha(DATA))
    assert path.read_bytes() == saved and not client.sent and not client.pages


def test_upload_id_must_be_saved_before_sending_parts(
    source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from lazaret_ml.trust import multipart

    def fail(*args: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(multipart, "_write_atomic", fail)
    client = Parts()
    with pytest.raises(BucketError, match="cannot save S3 upload ID"):
        uploader(source, client).put("file", source, sha(DATA))
    assert not client.sent
    assert client.calls[-1] == (
        "abort_multipart_upload",
        {"Bucket": "b", "Key": "models/file", "UploadId": "upload-1"},
    )


def test_completion_reply_lost(source: Path) -> None:
    client = interrupted(source)
    path = journal(source)
    client.fault = "lost"
    with pytest.raises(PendingUpload, match="TimeoutError"):
        uploader(source, client).put("file", source, sha(DATA))
    assert path.exists()
    assert uploader(source, client).matches("file", source, sha(DATA))
    assert not path.exists()


def test_first_part_keeps_signed_plan(
    tmp_path: Path, key: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bucket, "PART_SIZE", 1024)
    monkeypatch.setattr(bucket, "SINGLE_PUT_MAX", 4)
    client = Parts()
    client.fail_at = 1
    run = passed_run(tmp_path)
    store = RunStore(tmp_path / "runs", KEY)
    store.save(run)

    def promote() -> None:
        run_promote(
            run,
            config_for(tmp_path, key),
            Secrets(),
            tmp_path / "quarantine",
            tmp_path / "stage",
            store=store,
            bucket_factory=lambda *_: S3Bucket(client, "b", "models/", False),
        )
        store.save(run)

    promote()
    plan = run.publication
    assert plan and run.reservation and not client.objects
    run = store.load(run.run_id, require_mac=True)
    promote()
    assert run.promoted and run.publication == plan
    assert not list(store.path(run.run_id).parent.glob("s3-*.jsonl"))


def test_hard_exit_after_first_receipt(source: Path) -> None:
    child = """
from pathlib import Path
import os,sys
from test_multipart import Parts,uploader,DATA,sha,bucket
bucket.PART_SIZE=3
bucket.SINGLE_PUT_MAX=4
class Crash(Parts):
    def upload_part(self,**kw):
        if kw["PartNumber"]==2:
            os._exit(29)
        return super().upload_part(**kw)
uploader(Path(sys.argv[1]),Crash()).put("file",Path(sys.argv[1]),sha(DATA))
"""
    root = Path(__file__).resolve().parents[1]
    done = subprocess.run(  # noqa: S603 - fixed Python interpreter and local fixture
        [sys.executable, "-c", child, str(source)],
        env={**os.environ, "PYTHONPATH": os.pathsep.join([str(root / "src"), str(root / "tests")])},
        timeout=90,
    )
    assert done.returncode == 29
    client = Parts()
    client.uploads = 1
    client.remote[1] = DATA[:3]
    client.fail_at = 0
    uploader(source, client).put("file", source, sha(DATA))
    assert client.sent == [2, 3, 4] and client.objects["models/file"] == DATA
