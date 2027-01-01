"""DigitalOcean: Spaces as the trusted bucket, and Droplets for the GPU test and the
remote sandbox.

Droplets (:class:`Droplets`) are created and destroyed with DigitalOcean's Python
client, pydo (``pip install lazaret-ml[digitalocean]``), using ``DIGITALOCEAN_TOKEN``.
Spaces is reached with boto3, as DigitalOcean recommends: pydo has no object calls.

Spaces
------

Spaces speaks the S3 API, with less to enforce write-once (per the Spaces API reference):
it has versioning, but no object lock, and no ``If-None-Match`` on writes. So with
Spaces, write-once is checked by Lazaret rather than enforced by the store:

- ``storage.require_object_lock`` must be false, and versioning must be on, so a file
  replaced by someone else keeps its earlier version.
- Before each upload the key must not exist, and after it the ETag Spaces returns (the
  MD5 of what it stored, or of its parts) must match the file.
- ``lazaret verify`` downloads and hashes every file against the signed manifest, which
  is what a consumer should rely on.

There is no STS, so ``storage.promote_role_arn`` is not allowed. Credentials are a
Spaces access key in ``SPACES_ACCESS_KEY_ID`` / ``SPACES_SECRET_ACCESS_KEY``; give it
access to the trusted bucket only.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from lazaret_ml.gpu.machine import GpuSetupError
from lazaret_ml.gpu.provisioning import GpuCapacityUnavailable
from lazaret_ml.gpu.rental import Offer
from lazaret_ml.trust import bucket as store
from lazaret_ml.trust.bucket import BucketError, S3Bucket, bucket_and_prefix, reason

if TYPE_CHECKING:
    from lazaret_ml.config import DigitalOceanMachine, Secrets, StorageConfig

# Regions with Spaces Standard Storage.
REGIONS = frozenset(
    [
        "nyc3",
        "ams3",
        "sfo2",
        "sfo3",
        "sgp1",
        "lon1",
        "fra1",
        "tor1",
        "blr1",
        "syd1",
        "atl1",
        "ric1",
        "mkc1",
    ]
)
KEY_NAME = "SPACES_ACCESS_KEY_ID"
SECRET_NAME = "SPACES_SECRET_ACCESS_KEY"  # noqa: S105 - the variable name, not a value


def endpoint(region: str) -> str:
    return f"https://{region}.digitaloceanspaces.com"


def client(region: str | None, secrets: Secrets) -> Any:  # noqa: ANN401 - boto3 is untyped
    if region not in REGIONS:
        raise BucketError(f"{region} is not a Spaces region: {', '.join(sorted(REGIONS))}")
    if not (secrets.is_set(KEY_NAME) and secrets.is_set(SECRET_NAME)):
        raise BucketError(f"Spaces needs {KEY_NAME} and {SECRET_NAME}")
    try:
        import boto3
        from botocore.config import Config
    except ImportError:
        raise BucketError("boto3 is not installed; install lazaret-ml[promote]") from None
    try:
        return boto3.Session(
            region_name=region,
            aws_access_key_id=secrets.get(KEY_NAME) or "",
            aws_secret_access_key=secrets.get(SECRET_NAME) or "",
        ).client(
            "s3",
            endpoint_url=endpoint(region),
            # Send only the checksums Lazaret asks for: Spaces documents SHA-256, not
            # the CRC32 that boto3 adds by default.
            config=Config(
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )
    except Exception as exc:
        raise BucketError(f"cannot open Spaces: {reason(exc)}") from None


def object_store(storage: StorageConfig, secrets: Secrets) -> SpacesBucket:
    bucket, prefix = bucket_and_prefix(storage.trusted_bucket)
    return SpacesBucket(client(storage.region, secrets), bucket, prefix, storage.region)


def md5_etag(path: Path) -> str:
    """The ETag Spaces gives a file uploaded the way :class:`SpacesBucket` uploads it."""
    if path.stat().st_size <= store.SINGLE_PUT_MAX:
        digest = hashlib.md5(usedforsecurity=False)
        with path.open("rb") as handle:
            while chunk := handle.read(1024 * 1024):
                digest.update(chunk)
        return digest.hexdigest()
    parts = b""
    count = 0
    with path.open("rb") as handle:
        while chunk := handle.read(store.PART_SIZE):
            parts += hashlib.md5(chunk, usedforsecurity=False).digest()
            count += 1
    return f"{hashlib.md5(parts, usedforsecurity=False).hexdigest()}-{count}"


class SpacesBucket(S3Bucket):
    @staticmethod
    def _part_size(size: int) -> int:
        # Spaces uses the fixed part boundaries in md5_etag.
        return store.PART_SIZE

    def __init__(self, client: Any, bucket: str, prefix: str, region: str) -> None:  # noqa: ANN401
        super().__init__(client, bucket, prefix, require_object_lock=False)
        self.region = region

    def _if_absent(self) -> dict[str, str]:
        return {}  # Spaces does not support If-None-Match on writes

    def describe(self) -> str:
        try:
            versioning = self.client.get_bucket_versioning(Bucket=self.bucket)
        except Exception as exc:
            raise BucketError(f"cannot read bucket {self.bucket}: {reason(exc)}") from None
        if versioning.get("Status") != "Enabled":
            raise BucketError(
                f"bucket {self.bucket} does not have versioning on (turn it on with the API)"
            )
        return (
            f"s3://{self.bucket} on DigitalOcean Spaces ({self.region}), versioned; "
            "no object lock, so write-once is checked by Lazaret, not enforced by the store"
        )

    def put(self, key: str, path: Path, sha256: str) -> None:
        if self._head(key) is not None:
            raise BucketError(f"{key} already exists; promoted files are never replaced")
        expected = md5_etag(path)
        try:
            stored = self._upload(self.prefix + key, path, sha256)
        except BucketError:
            raise
        except Exception as exc:
            raise BucketError(f"upload of {key} failed: {reason(exc)}") from None
        if stored.strip('"') != expected:
            raise BucketError(f"{key}: Spaces stored different bytes (ETag {stored})")
        head = self._head(key)
        if (
            head is None
            or head.get("ContentLength") != path.stat().st_size
            or str(head.get("ETag", "")).strip('"') != expected
        ):
            raise BucketError(f"{key}: Spaces object changed after upload")

    def matches(self, key: str, path: Path, sha256: str) -> bool | None:
        head = self._head(key)
        if head is None:
            return None
        if head.get("ContentLength") != path.stat().st_size:
            return False
        return str(head.get("ETag", "")).strip('"') == md5_etag(path)

    def has(self, key: str, sha256: str) -> bool | None:
        head = self._head(key)
        if head is None:
            return None
        etag = head.get("ETag")
        if not isinstance(etag, str) or not etag:
            raise BucketError(f"missing ETag for {key}")
        # Spaces gives no SHA-256 back, so read the object and hash it.
        digest, length = self._stream(key, etag=etag)
        return length == head.get("ContentLength") and digest == sha256

    def _head(self, key: str) -> dict[str, Any] | None:
        try:
            head: dict[str, Any] = self.client.head_object(
                Bucket=self.bucket, Key=self.prefix + key
            )
        except Exception as exc:
            if reason(exc).split(":")[0] in {"404", "NoSuchKey", "NotFound"}:
                return None
            raise BucketError(f"cannot check {key}: {reason(exc)}") from None
        return head


# What the API says when a size has no free machine in a region at the moment.
NO_CAPACITY = "Size is not available in this region"


def _gpu_count(size: str) -> int:
    """The GPU count in a size slug such as gpu-h100x8-640gb; 1 if it has none."""
    found = re.match(r"^gpu-[a-z0-9]+x([1-9][0-9]*)-", size)
    return int(found[1]) if found else 1


# The NVIDIA AI/ML-ready image for each GPU count; eight GPUs need the one with NVLink.
GPU_IMAGES = {1: "gpu-h100x1-base", 8: "gpu-h100x8-base"}


def _client(secrets: Secrets, purpose: str) -> Any:  # noqa: ANN401 - pydo is untyped
    token = secrets.get("DIGITALOCEAN_TOKEN")
    if not token:
        raise GpuSetupError(f"{purpose} on DigitalOcean needs DIGITALOCEAN_TOKEN")
    try:
        from pydo import Client
    except ImportError:
        raise GpuSetupError("pydo is not installed; install lazaret-ml[digitalocean]") from None
    return Client(token=token)


def sizes(secrets: Secrets, client: Any = None) -> list[Offer]:  # noqa: ANN401
    """Every Droplet size, with its price and the regions that have it now."""
    client = client or _client(secrets, "a GPU rental")
    found: list[Offer] = []
    try:
        for page in range(1, 11):
            reply = client.sizes.list(per_page=200, page=page)
            found += [_offer(row) for row in reply["sizes"]]
            if not reply.get("links", {}).get("pages", {}).get("next"):
                return found
    except Exception as exc:
        raise GpuSetupError(
            f"cannot read DigitalOcean's machine sizes: {type(exc).__name__}"
        ) from None
    raise GpuSetupError("cannot read DigitalOcean's machine sizes: the list does not end")


def _offer(row: dict[str, Any]) -> Offer:
    gpu = row.get("gpu_info") or {}
    vram = gpu.get("vram") or {}
    if gpu and str(vram.get("unit")).lower() != "gib":
        raise ValueError("GPU memory in an unknown unit")
    return Offer(
        size=str(row["slug"]),
        regions=tuple(map(str, row["regions"])) if row["available"] else (),
        hourly=float(row["price_hourly"]),
        disk_gb=float(row["disk"]),
        gpus=int(gpu.get("count") or 0),
        memory_gib=float(vram.get("amount") or 0),
        model=str(gpu.get("model") or ""),
    )


def serves(offer: Offer) -> bool:
    """Whether the GPU test can use this size: NVIDIA, a GPU count with a known image, and
    not a spot machine, which can be taken back during the test."""
    return (
        offer.model.startswith("nvidia")
        and offer.gpus in GPU_IMAGES
        and not offer.size.endswith("-spot")
    )


class Droplets:
    """Droplets for one job, tagged ``lazaret``. Only this host holds the token."""

    def __init__(
        self,
        config: DigitalOceanMachine,
        secrets: Secrets,
        client: Any = None,  # noqa: ANN401
        purpose: str = "the GPU test",
    ) -> None:
        self.config = config
        self.purpose = purpose
        self.ssh_user = config.ssh_user
        if client is None:
            client = _client(secrets, purpose)
        self.client = client
        self.key_id: int | None = None  # this job's account SSH key, while it exists

    def authorize(self, name: str, public_key: str) -> None:
        """Register this job's login key with the account, for images that require one.

        The NVIDIA GPU images refuse a Droplet created without an account SSH key. The
        key is this job's own, made for the session; it is removed again with the
        Droplet, or at once if the Droplet cannot be created.
        """
        done = self.client.ssh_keys.create(body={"name": name, "public_key": public_key})
        self.key_id = int(done["ssh_key"]["id"])

    def _forget_key(self) -> None:
        if self.key_id is not None:
            self.client.ssh_keys.delete(ssh_key_identifier=self.key_id)
            self.key_id = None

    def create(self, name: str, user_data: str) -> str:
        body: dict[str, Any] = {
            "name": name,
            "region": self.config.region,
            "size": self.config.size,
            "image": self.config.image,
            "user_data": user_data,
            "tags": ["lazaret"],
            "monitoring": False,
            "backups": False,
        }
        if self.key_id is not None:
            body["ssh_keys"] = [self.key_id]
        try:
            done = self.client.droplets.create(body=body)
        except BaseException as exc:
            self._forget_key()
            # No machine of this size free in the region right now: coverage, not setup.
            if self.purpose == "the GPU test" and NO_CAPACITY in str(exc):
                count = _gpu_count(self.config.size)
                raise GpuCapacityUnavailable(
                    count,
                    "digitalocean",
                    f"{self.config.size} is not available in {self.config.region} right now",
                ) from None
            raise
        return str(done["droplet"]["id"])

    def address(self, machine_id: str) -> str | None:
        response = self.client.droplets.get(droplet_id=int(machine_id))
        droplet = response.get("droplet") if isinstance(response, dict) else None
        if not isinstance(droplet, dict):
            # Just after create the GET can briefly return a body without the
            # droplet (registration lag or a transient error). Keep polling.
            return None
        if droplet.get("status") != "active":
            return None
        for network in droplet.get("networks", {}).get("v4", []):
            if network.get("type") == "public":
                return str(network["ip_address"])
        return None

    def find_sandbox(self, name: str) -> tuple[str, str] | None:
        response = self.client.droplets.list(name=name, per_page=2)
        rows = response["droplets"]
        if response.get("links", {}).get("pages", {}).get("next") or len(rows) > 1:
            raise ValueError("ambiguous Droplet name")
        if not rows:
            return None
        row = rows[0]
        if (
            row["name"] != name
            or row["region"]["slug"] != self.config.region
            or not isinstance(row["tags"], list)
            or "lazaret" not in row["tags"]
            or type(row["id"]) is not int
            or row["id"] <= 0
            or row["status"] not in ("new", "active", "off", "archive")
        ):
            raise ValueError("unverified Droplet")
        return str(row["id"]), row["status"]

    def destroy(self, machine_id: str) -> None:
        try:
            self.client.droplets.destroy(droplet_id=int(machine_id))
        finally:
            self._forget_key()
