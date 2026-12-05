"""Volumes that Blokhus mounts in a ``BlokhusSandbox``: the authored model and the mount policy. Experimental.

``blokhus.py``'s create activity coordinates; this module decides what goes to Blokhus and what a failure means:

- the credentials: the worker's ``volume_source_provider`` returns them inside the create activity, as the
  session's user, and they go to Blokhus only, which seals them. The SDK ships no provider: a worker that mounts
  volumes sets one, and a sandbox with volumes on a worker without one fails at once;
- the sandbox's lifetime: it ends ``VOLUME_CREDENTIAL_MARGIN_SECONDS`` before the credentials it was created with
  expire. That absolute expiry is stored in the sandbox's metadata at create, so a retried create, which gets the same
  sandbox through its idempotency key, keeps the first credentials' expiry instead of fresh ones';
- the failures that are final: a refused credential, a missing volume, a provider refusal, and a create that
  outlives this module's own deadline.

The Blokhus SDK is imported lazily, as in ``blokhus.py``.
"""

import asyncio
import posixpath
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, TypeAdapter, field_validator
from temporalio.exceptions import ApplicationError

from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents.sdk.sandbox.refusal import SANDBOX_CREATE_REFUSED_ERROR_TYPE

if TYPE_CHECKING:
    from blokhus import Sandbox, VolumeMount

logger = get_logger(__name__)

# Blokhus mounts at most 16 volumes in a sandbox, all set at create.
MAX_VOLUMES = 16
# A sandbox that mounts volumes ends this long before its credentials expire, so a Session meets a replacement
# sandbox with fresh credentials instead of a mount whose writes no longer reach the volume.
VOLUME_CREDENTIAL_MARGIN_SECONDS = 15 * 60
# How long a create that mounts volumes may take. A mount whose upstream never answers leaves the sandbox starting
# with no error, and a retry would wait on that same sandbox through its idempotency key.
VOLUME_CREATE_DEADLINE_SECONDS: float = 5 * 60
# The sandbox's metadata key for the absolute expiry, in Unix seconds, of the credentials it was created with.
VOLUMES_EXPIRE_AT_METADATA = "volumes_expire_at"
# What the sandbox API's 503 says when a mount fails. It sets no `reason` or `failure_reason` on it, so the
# message decides:
# - a message with the `volume_mount_failed:` prefix, as when the volume does not exist: final;
# - after `volume_mount_failed: timed out:` the API places the sandbox on another host: retryable.
MOUNT_FAILED_MESSAGE = "volume_mount_failed:"
MOUNT_TIMED_OUT_MESSAGE = "volume_mount_failed: timed out:"
# The shortest lifetime worth giving a sandbox: less, and its credentials expire before it is useful.
_MIN_TTL_SECONDS = 60


class BlokhusVolume(BaseModel):
    """A volume that Blokhus mounts in the sandbox, as the session's user. Experimental.

    The worker's volume source issues each sandbox credentials for its volumes when it is created, and Blokhus keeps
    them on the node: the sandbox, the session and its history never hold them. The last writer of a file wins.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    volume: str = Field(min_length=1, max_length=255)
    """The volume's name, which the worker's volume source resolves for the session's user. It must exist: the
    sandbox does not start without it."""
    path: str
    """Where the volume appears in the sandbox, an absolute path such as ``"/workspace/documents"``."""
    ref: str = Field(default="main", min_length=1)
    """The volume's ref."""
    read_only: bool = False
    """Whether writes under ``path`` fail."""

    @field_validator("volume")
    @classmethod
    def _require_a_name(cls, volume: str) -> str:
        if "/" in volume or volume != volume.strip():
            raise ValueError(f"BlokhusVolume takes a volume name, not {volume!r}")
        return volume

    @field_validator("path")
    @classmethod
    def _require_absolute_path(cls, path: str) -> str:
        if not path.startswith("/") or posixpath.normpath(path) != path or path == "/":
            raise ValueError(f"BlokhusVolume mounts at an absolute, normalized path below /, not {path!r}")
        return path


def check_volumes(volumes: tuple[BlokhusVolume, ...]) -> tuple[BlokhusVolume, ...]:
    """``volumes``, if one sandbox can mount them all: at most 16, each at its own path, and each volume all read-only
    or all read-write."""
    if len(volumes) > MAX_VOLUMES:
        raise ValueError(f"BlokhusSandbox mounts at most {MAX_VOLUMES} volumes")
    paths = [volume.path for volume in volumes]
    if len(set(paths)) != len(paths):
        raise ValueError("BlokhusSandbox mounts each of its volumes at its own path")
    # One credential covers every mount of a volume: a read-write mount would make it read-write for the read-only one.
    modes: dict[str, set[bool]] = {}
    for volume in volumes:
        modes.setdefault(volume.volume, set()).add(volume.read_only)
    if mixed := sorted(name for name, read_only in modes.items() if len(read_only) > 1):
        raise ValueError(
            f"BlokhusSandbox mounts every mount of a volume read-only, or every one read-write: {', '.join(mixed)}"
        )
    return volumes


Volumes = Annotated[tuple[BlokhusVolume, ...], AfterValidator(check_volumes)]
"""A list of volumes as every input boundary reads it, a definition and a restored sandbox's state alike: each volume,
then the list as a whole (`check_volumes`), so no path skips the aggregate rules."""

VOLUMES: TypeAdapter[tuple[BlokhusVolume, ...]] = TypeAdapter(Volumes)


@dataclass(frozen=True)
class BlokhusVolumeSource:
    """Where Blokhus reads a sandbox's volumes, with the credentials it seals. ``repr`` leaves the credentials out."""

    url: str
    token: str = field(repr=False)
    proxy: str = field(repr=False)
    ca_bundle: str = field(repr=False)
    expires_at: int
    """When the credentials expire, in Unix seconds."""


type VolumeSourceProvider = Callable[[tuple[BlokhusVolume, ...]], Awaitable[BlokhusVolumeSource]]
"""Issues the credentials for a sandbox's volumes, as the session's user, inside the create activity.

It raises ``refused(...)`` for an answer that asking again would repeat, and anything else to let the activity retry.
Its messages must never quote a credential."""

volume_source_provider: VolumeSourceProvider | None = None
"""The worker's volume source. The SDK ships none: a worker whose agents mount volumes sets it at import, before any
sandbox is created, as it sets ``blokhus.mistral_token_provider``."""


@dataclass(frozen=True)
class VolumeMounts:
    """What one create sends Blokhus for its volumes. ``repr`` leaves the mounts out: they hold the credentials."""

    volumes: list["VolumeMount"] = field(repr=False)
    expires_at: int
    """When the credentials expire, in Unix seconds."""

    @property
    def metadata(self) -> dict[str, str]:
        """The sandbox's metadata entry that keeps ``expires_at`` with the sandbox, for a retried create."""
        return {VOLUMES_EXPIRE_AT_METADATA: str(self.expires_at)}


def _now() -> float:
    return time.time()


def volume_names(volumes: Sequence[BlokhusVolume]) -> list[str]:
    """The distinct names of ``volumes``, sorted: what a message or a log line may say about them."""
    return sorted({volume.volume for volume in volumes})


def refused(message: str) -> ApplicationError:
    """A final refusal of the sandbox's create: the activity does not retry it."""
    return ApplicationError(message, type=SANDBOX_CREATE_REFUSED_ERROR_TYPE, non_retryable=True)


async def volume_mounts(volumes: tuple[BlokhusVolume, ...]) -> VolumeMounts:
    """Blokhus mounts for ``volumes``, with credentials the worker's volume source issues as the session's user.

    Called only inside the create activity: the credentials go to Blokhus, which seals them, and never into the
    activity's result, a log line or an error message.
    """
    from blokhus import VolumeMount, VolumeSource  # noqa: PLC0415

    names = volume_names(volumes)
    provider = volume_source_provider
    if provider is None:
        raise refused(f"This worker has no volume source to mount {', '.join(names)} with")
    source = await provider(volumes)
    try:
        blokhus_source = VolumeSource(
            url=source.url, token_value=source.token, proxy_value=source.proxy, ca_bundle=source.ca_bundle
        )
        mounts = [
            VolumeMount(
                volume=volume.volume,
                path=volume.path,
                ref=volume.ref,
                read_only=volume.read_only,
                source=blokhus_source,
            )
            for volume in volumes
        ]
    except ValueError:
        # The validation message could quote a credential.
        raise refused(f"Blokhus refused the mounts of {', '.join(names)}") from None
    logger.info("blokhus_volume_credentials_issued", volumes=names, expires_at=source.expires_at)
    return VolumeMounts(volumes=mounts, expires_at=source.expires_at)


def volume_ttl_seconds(ttl_seconds: int, expires_at: int) -> int:
    """The sandbox lifetime to set now: ``ttl_seconds``, cut to end before the credentials expire at ``expires_at``.

    Computed right before each TTL update, from the absolute expiry, since Blokhus counts a TTL from the update.
    Renewing the credentials of a live sandbox is not built yet. A sandbox whose credentials expire too soon for any
    useful lifetime fails for good: a retry would get the same sandbox, with the same credentials.
    """
    remaining = int(expires_at - _now()) - VOLUME_CREDENTIAL_MARGIN_SECONDS
    if remaining < _MIN_TTL_SECONDS:
        raise refused("The sandbox's volume credentials expire too soon to use it")
    return min(ttl_seconds, remaining)


async def volume_expiry_of(sandbox: "Sandbox") -> int:
    """When the credentials the sandbox was created with expire, from its metadata.

    A retried create gets the sandbox the first attempt created, mounted with that attempt's credentials: its
    lifetime follows them, never the credentials this attempt got. A sandbox without the entry fails for good.
    """
    value = ((await sandbox.status()).metadata or {}).get(VOLUMES_EXPIRE_AT_METADATA, "")
    if not value.isdigit():
        raise refused("The Blokhus sandbox carries no expiry for its volume credentials")
    return int(value)


@asynccontextmanager
async def volume_create_deadline(volumes: Sequence[BlokhusVolume]) -> AsyncIterator[None]:
    """Fail a create that mounts volumes, for good, once it outlives ``VOLUME_CREATE_DEADLINE_SECONDS``.

    Only this deadline is final: a timeout of the Blokhus or HTTP client inside the create is raised as it is, so the
    activity's retries can clear it.
    """
    if not volumes:
        yield
        return
    try:
        async with asyncio.timeout(VOLUME_CREATE_DEADLINE_SECONDS) as deadline:
            yield
    except TimeoutError:
        if not deadline.expired():
            raise
        raise refused(
            f"Blokhus did not start the sandbox that mounts {', '.join(volume_names(volumes))} "
            f"within {VOLUME_CREATE_DEADLINE_SECONDS:g} s"
        ) from None


def volume_mount_refusal(error: BaseException, volumes: Sequence[BlokhusVolume]) -> ApplicationError | None:
    """The non-retryable error for a mount that failed for good, or None.

    Blokhus answers 409 ``volume_source_unauthorized`` when the volume's backend refuses the credentials, and 503 with
    a ``volume_mount_failed:`` message when the volume does not exist. That 503 looks transient, but a retry gets the
    same failed sandbox through the idempotency key. A mount that timed out on a node may succeed on another.
    """
    from blokhus import ApiError, SandboxSDKError  # noqa: PLC0415
    from blokhus_common.models import SandboxFailureReason  # noqa: PLC0415

    if not volumes or not isinstance(error, SandboxSDKError) or not isinstance(error.detail, ApiError):
        return None
    detail = error.detail
    message = detail.message or ""
    names = ", ".join(volume_names(volumes))
    reasons = {detail.failure_reason, *(failure.failure_reason for failure in detail.failures or ())}
    if SandboxFailureReason.VOLUME_SOURCE_UNAUTHORIZED in reasons or "volume_source_unauthorized" in message:
        return refused(f"The volume source refused the sandbox's credentials for {names} (volume_source_unauthorized)")
    if detail.status == 503 and MOUNT_FAILED_MESSAGE in message and MOUNT_TIMED_OUT_MESSAGE not in message:
        return refused(f"Blokhus could not mount {names}: check that each volume exists (volume_mount_failed)")
    return None


__all__ = [
    "BlokhusVolume",
    "BlokhusVolumeSource",
    "VolumeMounts",
    "VolumeSourceProvider",
    "Volumes",
    "check_volumes",
    "refused",
    "volume_create_deadline",
    "volume_expiry_of",
    "volume_mount_refusal",
    "volume_mounts",
    "volume_names",
    "volume_source_provider",
    "volume_ttl_seconds",
]
