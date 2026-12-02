"""download_file の version_id (3.3.0。devdocs 3.4req 13 AU-06: 成果物の範囲の添付で指した版を取る)。

固定する契約:
  1. version_id を指すと、その版で存在を確かめて落とす
     (Azure: exists / download_blob に version_id、S3: head_object の VersionId と download_file の ExtraArgs、
     GCS: bucket.blob(..., generation=int))
  2. 無い版は無いオブジェクトと同じ失敗 (Azure BLOB_NOT_FOUND、S3・GCS OBJECT_NOT_FOUND)。GCS で数字でない値も同じ
  3. version_id を渡さなければ、今までと同じ呼び方 (追加の引数なし) で最新を落とす (S3 は公開の object_exists を呼ぶ)
  4. 空の version_id は無い版と同じ失敗 (最新を落とさない)

クラウドには繋がない: 構築を飛ばし (__new__)、SDK が呼ぶ各社のクライアントだけを呼び出しを記録する物にする。

実行: python -m pytest tests/storage/test_download_version.py -v
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agenticstar_platform.storage.azure import AzureBlobStorageClient


# ---------------------------------------------------------------- Azure
class _FakeAzureDownload:
    def chunks(self):
        yield b"selected-version"


class _FakeBlobClient:
    def __init__(self, existing_versions):
        self.existing_versions = existing_versions  # None = 最新だけ
        self.exists_calls: list = []
        self.download_calls: list = []

    def exists(self, **kwargs):
        self.exists_calls.append(kwargs)
        version = kwargs.get("version_id")
        return version is None or version in (self.existing_versions or ())

    def download_blob(self, **kwargs):
        self.download_calls.append(kwargs)
        return _FakeAzureDownload()


def _azure(fake: _FakeBlobClient) -> AzureBlobStorageClient:
    client = AzureBlobStorageClient.__new__(AzureBlobStorageClient)
    client._enabled = True
    client._get_blob_client = lambda name: fake
    return client


async def test_azure_downloads_the_given_version(tmp_path: Path) -> None:
    fake = _FakeBlobClient({"2026-11-08T00:00:00.0000000Z"})
    dest = tmp_path / "deck.pptx"
    result = await _azure(fake).download_file(
        "users/u1/deck.pptx", str(dest), version_id="2026-11-08T00:00:00.0000000Z"
    )
    assert result.success
    assert dest.read_bytes() == b"selected-version"
    assert fake.exists_calls == [{"version_id": "2026-11-08T00:00:00.0000000Z"}]
    assert fake.download_calls == [{"version_id": "2026-11-08T00:00:00.0000000Z"}]


async def test_azure_missing_version_is_not_found(tmp_path: Path) -> None:
    fake = _FakeBlobClient({"v1"})
    result = await _azure(fake).download_file("users/u1/deck.pptx", str(tmp_path / "d"), version_id="v9")
    assert not result.success
    assert result.error_code == "BLOB_NOT_FOUND"
    assert fake.download_calls == []


async def test_azure_without_version_calls_as_before(tmp_path: Path) -> None:
    fake = _FakeBlobClient(None)
    result = await _azure(fake).download_file("users/u1/deck.pptx", str(tmp_path / "d"))
    assert result.success
    assert fake.exists_calls == [{}]
    assert fake.download_calls == [{}]


@pytest.mark.parametrize("version_id", ["", "   "])
async def test_azure_empty_version_is_not_found(tmp_path: Path, version_id: str) -> None:
    fake = _FakeBlobClient(None)
    result = await _azure(fake).download_file("users/u1/deck.pptx", str(tmp_path / "d"), version_id=version_id)
    assert not result.success and result.error_code == "BLOB_NOT_FOUND"
    assert fake.exists_calls == [] and fake.download_calls == []


# ---------------------------------------------------------------- S3
# 各社の任意の依存が無い環境でも、ほかの社の試験は回るよう skip は社の試験の中だけにする
class _FakeS3:
    def __init__(self, existing_versions):
        self.existing_versions = existing_versions
        self.head_calls: list = []
        self.download_calls: list = []

    def head_object(self, **kwargs):
        self.head_calls.append(kwargs)
        version = kwargs.get("VersionId")
        if version is not None and version not in self.existing_versions:
            from botocore.exceptions import ClientError

            raise ClientError({"Error": {"Code": "404"}}, "HeadObject")
        return {}

    def download_file(self, bucket, key, filename, **kwargs):
        self.download_calls.append((bucket, key, kwargs))
        Path(filename).write_bytes(b"s3-version")


def _s3(fake: _FakeS3):
    pytest.importorskip("boto3")
    from agenticstar_platform.storage import S3Config
    from agenticstar_platform.storage.s3 import S3StorageClient

    client = S3StorageClient.__new__(S3StorageClient)
    client._enabled = True
    client._s3_client = fake
    client._s3_config = S3Config(bucket_name="bucket")
    return client


async def test_s3_downloads_the_given_version(tmp_path: Path) -> None:
    fake = _FakeS3({"v2"})
    dest = tmp_path / "report.docx"
    result = await _s3(fake).download_file("users/u1/report.docx", str(dest), version_id="v2")
    assert result.success
    assert dest.read_bytes() == b"s3-version"
    assert fake.head_calls == [{"Bucket": "bucket", "Key": "users/u1/report.docx", "VersionId": "v2"}]
    assert fake.download_calls == [("bucket", "users/u1/report.docx", {"ExtraArgs": {"VersionId": "v2"}})]


async def test_s3_missing_version_is_not_found(tmp_path: Path) -> None:
    fake = _FakeS3({"v2"})
    result = await _s3(fake).download_file("users/u1/report.docx", str(tmp_path / "d"), version_id="v9")
    assert not result.success
    assert result.error_code == "OBJECT_NOT_FOUND"
    assert fake.download_calls == []


async def test_s3_without_version_calls_as_before(tmp_path: Path) -> None:
    fake = _FakeS3(set())
    result = await _s3(fake).download_file("users/u1/report.docx", str(tmp_path / "d"))
    assert result.success
    assert fake.head_calls == [{"Bucket": "bucket", "Key": "users/u1/report.docx"}]
    assert fake.download_calls == [("bucket", "users/u1/report.docx", {})]
    assert await _s3(fake).object_exists("users/u1/report.docx") is True


async def test_s3_empty_version_is_not_found(tmp_path: Path) -> None:
    fake = _FakeS3(set())
    result = await _s3(fake).download_file("users/u1/report.docx", str(tmp_path / "d"), version_id="")
    assert not result.success and result.error_code == "OBJECT_NOT_FOUND"
    assert fake.head_calls == [] and fake.download_calls == []


async def test_s3_without_version_keeps_calling_the_public_object_exists(tmp_path: Path) -> None:
    """object_exists を上書きした利用者のクライアントは、version_id を渡さなければ今までどおり上書きが効く。"""
    fake = _FakeS3(set())
    client = _s3(fake)

    async def _never(object_name):
        return False

    client.object_exists = _never
    result = await client.download_file("users/u1/report.docx", str(tmp_path / "d"))
    assert not result.success and result.error_code == "OBJECT_NOT_FOUND" and fake.download_calls == []


# ---------------------------------------------------------------- GCS
class _FakeGcsBlob:
    def __init__(self, exists: bool):
        self._exists = exists

    def exists(self):
        return self._exists

    def download_to_filename(self, filename):
        Path(filename).write_bytes(b"gcs-generation")


class _FakeBucket:
    def __init__(self, generations):
        self.generations = generations
        self.blob_calls: list = []

    def blob(self, name, **kwargs):
        self.blob_calls.append((name, kwargs))
        generation = kwargs.get("generation")
        return _FakeGcsBlob(generation is None or generation in self.generations)


def _gcs(bucket: _FakeBucket):
    pytest.importorskip("google.cloud.storage")
    from agenticstar_platform.storage.gcs import GCSStorageClient

    client = GCSStorageClient.__new__(GCSStorageClient)
    client._enabled = True
    client._bucket = bucket
    return client


async def test_gcs_downloads_the_given_generation(tmp_path: Path) -> None:
    bucket = _FakeBucket({1730000000000001})
    dest = tmp_path / "sheet.xlsx"
    result = await _gcs(bucket).download_file("users/u1/sheet.xlsx", str(dest), version_id="1730000000000001")
    assert result.success
    assert dest.read_bytes() == b"gcs-generation"
    assert bucket.blob_calls == [("users/u1/sheet.xlsx", {"generation": 1730000000000001})]


@pytest.mark.parametrize("version_id", ["1730000000000009", "not-a-number", ""])
async def test_gcs_missing_or_invalid_generation_is_not_found(tmp_path: Path, version_id: str) -> None:
    bucket = _FakeBucket({1730000000000001})
    result = await _gcs(bucket).download_file("users/u1/sheet.xlsx", str(tmp_path / "d"), version_id=version_id)
    assert not result.success
    assert result.error_code == "OBJECT_NOT_FOUND"


async def test_gcs_without_version_calls_as_before(tmp_path: Path) -> None:
    bucket = _FakeBucket(set())
    result = await _gcs(bucket).download_file("users/u1/sheet.xlsx", str(tmp_path / "d"))
    assert result.success
    assert bucket.blob_calls == [("users/u1/sheet.xlsx", {})]
