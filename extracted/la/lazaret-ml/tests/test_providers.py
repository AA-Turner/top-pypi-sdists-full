"""Object store providers: AWS S3 and DigitalOcean Spaces."""

import io
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from lazaret_ml.config import Config, DigitalOceanMachine, GpuTestConfig, Secrets, StorageConfig
from lazaret_ml.gpu.provisioning import GpuCapacityUnavailable, select_machine
from lazaret_ml.providers import digitalocean
from lazaret_ml.providers.digitalocean import SpacesBucket, md5_etag
from lazaret_ml.steps.promote import MARKER
from lazaret_ml.trust import bucket as bucket_module
from lazaret_ml.trust.bucket import BucketError, make_bucket
from lazaret_ml.trust.verify import S3Reader, VerifyError, make_reader
from test_promote import FakeS3, checks, config_for, key, md5, passed_run, promote, sha

__all__ = ["key"]  # the fixture

KEYS = Secrets({"SPACES_ACCESS_KEY_ID": "id", "SPACES_SECRET_ACCESS_KEY": "secret"})


def test_select_digitalocean_gpu_size_and_image_together() -> None:
    gpu = GpuTestConfig.model_validate(
        {
            "provider": "digitalocean",
            "digitalocean": {
                "sizes_by_gpu_count": {8: {"size": "gpu-h100x8-640gb", "image": "gpu-h100x8-base"}}
            },
        }
    )
    selected = select_machine(gpu, 8)
    assert selected.digitalocean.size == "gpu-h100x8-640gb"
    assert selected.digitalocean.image == "gpu-h100x8-base"
    assert selected.digitalocean.region == gpu.digitalocean.region
    assert gpu.digitalocean.size == "gpu-h100x1-80gb"


@pytest.mark.parametrize("provider", ["digitalocean", "lambda", "aws"])
def test_gpu_selection_does_not_use_smaller_configured_instance(provider: str) -> None:
    gpu = GpuTestConfig.model_validate(
        {
            "provider": provider,
            "lambda_cloud": {"ssh_key_name": "test-key"},
            "aws": {"security_group_id": "sg-1"},
        }
    )
    with pytest.raises(GpuCapacityUnavailable, match=f"no 8-GPU instance from {provider}"):
        select_machine(gpu, 8)


def test_aws_gpu_mapping_preserves_disk_and_region() -> None:
    gpu = GpuTestConfig.model_validate(
        {
            "provider": "aws",
            "aws": {
                "security_group_id": "sg-1",
                "instance_types_by_gpu_count": {8: "p5.48xlarge"},
                "disk_gb": 1000,
            },
        }
    )
    selected = select_machine(gpu, 8)
    assert selected.aws.instance_type == "p5.48xlarge"
    assert selected.aws.disk_gb == 1000 and selected.aws.region == gpu.aws.region


class FakeSpaces(FakeS3):
    """Spaces: no object lock, no If-None-Match on writes, no checksums on HEAD."""

    def __init__(self, versioning: str = "Enabled", stores: bytes | None = None) -> None:
        super().__init__(versioning=versioning)
        self.stores = stores  # bytes to store instead of the upload, to test the ETag check

    def head_object(self, **kw: Any) -> dict[str, Any]:
        assert "ChecksumMode" not in kw
        head = super().head_object(**kw)
        del head["ChecksumSHA256"]
        return head

    def get_object(self, **kw: Any) -> dict[str, Any]:
        if "IfMatch" in kw and kw["IfMatch"] != self.etags[kw["Key"]]:
            raise RuntimeError("PreconditionFailed")
        return {"Body": io.BytesIO(self.objects[kw["Key"]])}

    def put_object(self, **kw: Any) -> dict[str, str]:
        assert "IfNoneMatch" not in kw
        done = super().put_object(**kw)
        if self.stores is not None:
            self.objects[kw["Key"]] = self.stores
            self.etags[kw["Key"]] = done["ETag"] = f'"{md5(self.stores)}"'
        return done

    def complete_multipart_upload(self, **kw: Any) -> dict[str, str]:
        assert "IfNoneMatch" not in kw
        return super().complete_multipart_upload(**kw)


def storage(**extra: Any) -> StorageConfig:
    return StorageConfig.model_validate(
        {
            "trusted_bucket": "s3://b/models/",
            "quarantine_bucket": "s3://b/quarantine/",
            "region": "nyc3",
            "provider": "digitalocean",
            "require_object_lock": False,
            **extra,
        }
    )


def test_aws_is_the_default_provider() -> None:
    config = Config.model_validate(
        {
            "storage": {
                "trusted_bucket": "s3://b/models/",
                "quarantine_bucket": "s3://b/q/",
                "region": "us-west-2",
            },
            "policy": {"allowed_formats": ["safetensors"], "allowed_licenses": ["mit"]},
        }
    )
    assert config.storage.provider == "aws"


def test_spaces_config_refuses_object_lock_and_roles() -> None:
    with pytest.raises(ValidationError, match="Spaces has no object lock"):
        storage(require_object_lock=True)
    with pytest.raises(ValidationError, match="no roles"):
        storage(promote_role_arn="arn:aws:iam::1:role/x")
    with pytest.raises(ValidationError):
        storage(provider="lambda")


def test_spaces_client_needs_a_region_and_keys() -> None:
    with pytest.raises(BucketError, match="not a Spaces region"):
        digitalocean.client("us-west-2", KEYS)
    with pytest.raises(BucketError, match="SPACES_ACCESS_KEY_ID"):
        digitalocean.client("nyc3", Secrets())
    client = digitalocean.client("nyc3", KEYS)
    assert client.meta.endpoint_url == "https://nyc3.digitaloceanspaces.com"


def test_make_bucket_uses_the_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(digitalocean, "client", lambda region, secrets: FakeSpaces())
    found = make_bucket(storage(), KEYS)
    assert isinstance(found, SpacesBucket)
    assert "not enforced by the store" in found.describe()


def test_spaces_needs_versioning() -> None:
    with pytest.raises(BucketError, match="versioning"):
        SpacesBucket(FakeSpaces(versioning="Suspended"), "b", "", "nyc3").describe()


def test_spaces_put_checks_the_key_is_new_and_the_etag(tmp_path: Path) -> None:
    client = FakeSpaces()
    bucket = SpacesBucket(client, "b", "models/", "nyc3")
    source = tmp_path / "f"
    source.write_bytes(b"weights")
    assert bucket.matches("k", source, sha(b"weights")) is None
    bucket.put("k", source, sha(b"weights"))
    assert client.objects["models/k"] == b"weights"
    assert client.calls[0][1]["ChecksumSHA256"]  # Spaces checks SHA-256 on upload
    assert bucket.matches("k", source, sha(b"weights")) is True
    with pytest.raises(BucketError, match="already exists"):
        bucket.put("k", source, sha(b"weights"))
    other = tmp_path / "g"
    other.write_bytes(b"weightz")
    assert bucket.matches("k", other, sha(b"weightz")) is False


def test_spaces_refuses_an_upload_it_stored_differently(tmp_path: Path) -> None:
    source = tmp_path / "f"
    source.write_bytes(b"weights")
    bucket = SpacesBucket(FakeSpaces(stores=b"tampered"), "b", "", "nyc3")
    with pytest.raises(BucketError, match="stored different bytes"):
        bucket.put("k", source, sha(b"weights"))


def test_spaces_detects_an_object_change_after_upload(tmp_path: Path) -> None:
    class ChangedAfterPut(FakeSpaces):
        def put_object(self, **kw: Any) -> dict[str, str]:
            done = super().put_object(**kw)
            self.etags[kw["Key"]] = f'"{md5(b"other bytes")}"'
            return done

    source = tmp_path / "f"
    source.write_bytes(b"weights")
    bucket = SpacesBucket(ChangedAfterPut(), "b", "", "nyc3")
    with pytest.raises(BucketError, match="changed after upload"):
        bucket.put("k", source, sha(b"weights"))


def test_spaces_large_files_go_up_in_parts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bucket_module, "SINGLE_PUT_MAX", 4)
    monkeypatch.setattr(bucket_module, "PART_SIZE", 3)
    client = FakeSpaces()
    bucket = SpacesBucket(client, "b", "", "nyc3")
    source = tmp_path / "f"
    source.write_bytes(b"abcdefgh")
    assert md5_etag(source).endswith("-3")
    bucket.put("k", source, sha(b"abcdefgh"))
    assert client.objects["k"] == b"abcdefgh"
    assert bucket.matches("k", source, sha(b"abcdefgh")) is True


def test_spaces_hashes_an_object_it_has_no_checksum_for(tmp_path: Path) -> None:
    client = FakeSpaces()
    bucket = SpacesBucket(client, "b", "models/", "nyc3")
    source = tmp_path / "f"
    source.write_bytes(b"weights")
    assert bucket.has("k", sha(b"weights")) is None
    bucket.put("k", source, sha(b"weights"))
    assert bucket.has("k", sha(b"weights")) is True
    assert bucket.has("k", sha(b"weightz")) is False
    client.objects["models/k"] = b"weightz"  # not what the listing said
    assert bucket.has("k", sha(b"weights")) is False


def test_spaces_never_guesses_about_an_object_it_cannot_read(tmp_path: Path) -> None:
    class Replaced(FakeSpaces):
        def get_object(self, **kw: Any) -> dict[str, Any]:
            self.etags[kw["Key"]] = '"another"'  # replaced since it was looked at
            return super().get_object(**kw)

    client = Replaced()
    bucket = SpacesBucket(client, "b", "", "nyc3")
    source = tmp_path / "f"
    source.write_bytes(b"weights")
    bucket.put("k", source, sha(b"weights"))
    with pytest.raises(BucketError, match="cannot read k"):
        bucket.has("k", sha(b"weights"))
    client.etags["k"] = ""
    with pytest.raises(BucketError, match="missing ETag"):
        bucket.has("k", sha(b"weights"))


def test_a_lost_reply_to_the_last_upload_is_reconciled_on_spaces(tmp_path: Path, key: Path) -> None:
    class LostReply(FakeSpaces):
        lost = False

        def put_object(self, **kw: Any) -> dict[str, str]:
            done = super().put_object(**kw)
            if kw["Key"].endswith(MARKER) and not self.lost:
                self.lost = True
                raise RuntimeError("timed out")
            return done

    client = LostReply()
    config = config_for(tmp_path, key)
    run = passed_run(tmp_path)

    def spaces(*_: object) -> SpacesBucket:
        return SpacesBucket(client, "b", "models/", "nyc3")

    first = promote(tmp_path, run, config, None, spaces).promoted
    assert client.lost and first is None
    second = promote(tmp_path, run, config, None, spaces).promoted
    assert second is not None, checks(run)
    again = promote(tmp_path, passed_run(tmp_path), config, None, spaces)
    assert again.promoted is None
    assert "is already promoted" in checks(again)["upload"][1]


def test_a_listing_cut_short_is_an_error() -> None:
    class Truncated:
        def list_objects_v2(self, **kw: Any) -> dict[str, Any]:
            return {"Contents": [{"Key": "m/a"}], "IsTruncated": True}

    with pytest.raises(BucketError, match="cut short"):
        S3Reader(Truncated(), "b", "m/").keys()


def test_verify_reads_spaces_with_spaces_keys() -> None:
    with pytest.raises(VerifyError, match="SPACES_ACCESS_KEY_ID"):
        make_reader("s3://b/models/o/m/" + "a" * 40 + "/", "nyc3", Secrets(), "digitalocean")
    reader = make_reader("s3://b/models/o/m/" + "a" * 40 + "/", "nyc3", KEYS, "digitalocean")
    assert isinstance(reader, S3Reader)
    assert reader.prefix == "models/o/m/" + "a" * 40 + "/"


class _FakeDroplets:
    def __init__(self, response: Any) -> None:
        self.response = response
        self.gets = 0

    def get(self, droplet_id: int) -> Any:
        self.gets += 1
        return self.response


class _FakeDOClient:
    def __init__(self, response: Any) -> None:
        self.droplets = _FakeDroplets(response)


def _droplets(response: Any) -> digitalocean.Droplets:
    return digitalocean.Droplets(DigitalOceanMachine(), Secrets({}), client=_FakeDOClient(response))


def test_do_address_polls_through_a_body_without_the_droplet() -> None:
    # Just after create, the GET can briefly return a body with no droplet (registration
    # lag or a transient error). address() must return None so the caller keeps polling,
    # not raise KeyError.
    assert _droplets({}).address("123") is None
    assert _droplets({"id": "too_many_requests", "message": "slow down"}).address("123") is None


def test_do_address_is_none_until_the_droplet_is_active() -> None:
    assert _droplets({"droplet": {"status": "new"}}).address("123") is None


def test_do_address_returns_the_public_ipv4_when_active() -> None:
    droplet = {
        "status": "active",
        "networks": {
            "v4": [
                {"type": "private", "ip_address": "10.0.0.1"},
                {"type": "public", "ip_address": "203.0.113.5"},
            ]
        },
    }
    assert _droplets({"droplet": droplet}).address("123") == "203.0.113.5"
