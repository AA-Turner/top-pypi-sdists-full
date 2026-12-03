from collections.abc import Mapping
from datetime import timedelta

import pydantic_core
from blokhus_common.models import (
    CreateVolumeRefRequest,
    CreateVolumeRequest,
    Volume,
    VolumeListResponse,
)

from . import _core, models


async def create_volume(
    name: str,
    *,
    exist_ok: bool = False,
    ttl: timedelta | None = None,
    config: models.ClientConfig | None = None,
) -> Volume:
    """Create a shared volume with an empty `main` ref; mount it with
    `VolumeMount`. An existing name raises a 409 `SandboxSDKError`, or with
    `exist_ok` returns the volume unchanged.

    With `ttl`, the volume and its files are deleted that long after creation,
    even while a sandbox mounts it.
    """
    body = pydantic_core.to_json(
        CreateVolumeRequest(name=name, exist_ok=exist_ok, ttl_seconds=_seconds(ttl))
    )
    payload = await _core.client(config).create_volume(body, _core.headers())
    return Volume.model_validate_json(payload)


async def get_volume(name: str, *, config: models.ClientConfig | None = None) -> Volume:
    payload = await _core.client(config).get_volume(name, _core.headers())
    return Volume.model_validate_json(payload)


async def list_volumes(
    *,
    labels: Mapping[str, str] | None = None,
    config: models.ClientConfig | None = None,
) -> list[Volume]:
    """List volumes; with `labels`, those that carry all of them, newest first."""
    payload = await _core.client(config).list_volumes(
        pydantic_core.to_json(dict(labels or {})), _core.headers()
    )
    return VolumeListResponse.model_validate_json(payload).volumes


async def delete_volume(
    name: str, *, config: models.ClientConfig | None = None
) -> None:
    """Delete a volume and its files. A volume that a running or paused sandbox
    mounts is refused with a conflict; a missing volume is not an error. A large
    volume's storage is freed in the background after this returns.
    """
    await _core.client(config).delete_volume(name, _core.headers())


async def create_volume_ref(
    name: str,
    ref: str,
    *,
    from_ref: str = "main",
    exist_ok: bool = False,
    ttl: timedelta | None = None,
    config: models.ClientConfig | None = None,
) -> Volume:
    """Branch `ref` from the current files of `from_ref`; they then diverge.

    An existing ref raises a 409 `SandboxSDKError`, or with `exist_ok` is kept
    unchanged. With `ttl`, the ref and its files are deleted that long after
    creation, even while a sandbox mounts it.
    """
    body = pydantic_core.to_json(
        CreateVolumeRefRequest(
            name=ref, from_ref=from_ref, exist_ok=exist_ok, ttl_seconds=_seconds(ttl)
        )
    )
    payload = await _core.client(config).create_volume_ref(name, body, _core.headers())
    return Volume.model_validate_json(payload)


def _seconds(ttl: timedelta | None) -> int | None:
    return None if ttl is None else max(1, round(ttl.total_seconds()))
