"""AWS multipart boundaries and recovery, using small files for transfers."""

from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.providers.digitalocean import SpacesBucket
from lazaret_ml.trust import bucket
from lazaret_ml.trust.bucket import BucketError, PendingUpload, S3Bucket
from test_multipart import DATA, Parts, journal, source, uploader
from test_promote import FakeS3, sha

__all__ = ["source"]
MIB = 1024**2
LIMIT = 10_000 * 64 * MIB
MAX = 10_000 * 5 * 1024**3


@pytest.mark.parametrize(
    "size,expected",
    [
        (256 * MIB + 1, 64),
        (LIMIT - 1, 64),
        (LIMIT, 64),
        (LIMIT + 1, 128),
        (2 * LIMIT, 128),
        (2 * LIMIT + 1, 192),
        (MAX - 1, 5120),
        (MAX, 5120),
    ],
)
def test_part_boundaries(size: int, expected: int) -> None:
    part = S3Bucket._part_size(size)
    assert part == expected * MIB
    assert (size + part - 1) // part <= 10_000
    assert SpacesBucket._part_size(size) == 64 * MIB


def test_too_large_refused_before_upload(source: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(BucketError, match="10,000"):
        S3Bucket._part_size(MAX + 1)
    monkeypatch.setattr(bucket, "MAX_PART_SIZE", 3)
    monkeypatch.setattr(bucket, "MAX_PARTS", 3)
    client = Parts()
    with pytest.raises(BucketError, match="10,000"):
        uploader(source, client).put("file", source, sha(DATA))
    assert client.uploads == 0 and not client.sent


def read_body(body: Any) -> bytes:
    if isinstance(body, bytes):
        return body
    # Exercise a partial read, a retry and EOF at the logical part boundary.
    assert body.tell() == 0
    first = body.read(1)
    body.seek(0)
    data = b"".join(iter(lambda: body.read(2), b""))
    assert data[:1] == first
    assert len(body) == body.tell() == len(data)
    assert body.read(1) == b""
    return data


class Streamed(Parts):
    def upload_part(self, **kw: Any) -> dict[str, str]:
        kw["Body"] = read_body(kw["Body"])
        return super().upload_part(**kw)


@pytest.mark.parametrize("size,expected_parts", [(10000, 10000), (10001, 5001)])
def test_real_part_count_with_scaled_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, size: int, expected_parts: int
) -> None:
    monkeypatch.setattr(bucket, "PART_SIZE", 1)
    monkeypatch.setattr(bucket, "SINGLE_PUT_MAX", 4)

    class Counting(FakeS3):
        def upload_part(self, **kw: Any) -> dict[str, str]:
            assert 1 <= kw["PartNumber"] <= 10000
            kw["Body"] = read_body(kw["Body"])
            return super().upload_part(**kw)

    path = tmp_path / "file"
    data = (b"abcdefgh" * 1300)[:size]
    path.write_bytes(data)
    client = Counting()
    target = S3Bucket(client, "b", "", False)
    target.put("file", path, sha(data))
    assert len(client.parts) == expected_parts
    assert client.objects["file"] == data
    assert target.matches("file", path, sha(data))


@pytest.mark.parametrize("lost", [False, True])
def test_resume_streamed_parts_and_recover_proof(
    source: Path, monkeypatch: pytest.MonkeyPatch, lost: bool
) -> None:
    monkeypatch.setattr(bucket, "MAX_PARTS", 3)
    client = Streamed()
    client.fail_at = 2
    with pytest.raises(PendingUpload):
        uploader(source, client).put("file", source, sha(DATA))
    assert client.remote == {1: DATA[:6], 2: DATA[6:]}
    path = journal(source)
    assert b'"part_size":6' in path.read_bytes()
    client.sent.clear()
    if lost:
        client.fault = "lost"
        with pytest.raises(PendingUpload):
            uploader(source, client).put("file", source, sha(DATA))
        assert path.exists()
    else:
        uploader(source, client).put("file", source, sha(DATA))
        assert not path.exists()
        assert uploader(source, client).matches("file", source, sha(DATA))
    assert client.sent == [2] and client.uploads == 1
    assert client.objects["models/file"] == DATA
    source.unlink()
    assert uploader(source, client).has("file", sha(DATA))
    assert not path.exists()
    client.checksums["models/file"] = "wrong-2"
    assert not uploader(source, client).has("file", sha(DATA))


def test_resume_refuses_changed_layout(source: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bucket, "MAX_PARTS", 3)
    client = Streamed()
    client.fail_at = 2
    with pytest.raises(PendingUpload):
        uploader(source, client).put("file", source, sha(DATA))
    saved = journal(source).read_bytes()
    source.write_bytes(DATA[:7])
    with pytest.raises(PendingUpload, match="checkpoint"):
        uploader(source, client).put("file", source, sha(DATA))
    assert client.uploads == 1 and not client.pages
    assert journal(source).read_bytes() == saved


@pytest.mark.parametrize("replacement", [DATA[:4], DATA + b"extra", b"x" * len(DATA)])
def test_staged_file_changes_before_first_read(
    source: Path, monkeypatch: pytest.MonkeyPatch, replacement: bytes
) -> None:
    monkeypatch.setattr(bucket, "MAX_PARTS", 3)

    class Changed(Streamed):
        def create_multipart_upload(self, **kw: Any) -> dict[str, str]:
            source.write_bytes(replacement)
            return super().create_multipart_upload(**kw)

    client = Changed()
    with pytest.raises(BucketError, match=r"truncated|changed after"):
        uploader(source, client).put("file", source, sha(DATA))
    assert client.calls[-1][0] == "abort_multipart_upload"
    assert not client.objects
    assert not list(source.parent.rglob("s3-*.jsonl"))


def test_hashes_large_parts_in_bounded_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    import io

    class Bounded(io.BytesIO):
        def read(self, size: int | None = -1) -> bytes:
            assert size is not None and 0 < size <= 3
            return super().read(size)

    monkeypatch.setattr(bucket, "PART_SIZE", 3)
    digest, buffer = bucket._hash_part(Bounded(DATA), len(DATA))
    assert digest.hex() == sha(DATA) and buffer is None
