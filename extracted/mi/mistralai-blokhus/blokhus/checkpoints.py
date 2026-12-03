from collections.abc import Mapping, Sequence

import pydantic_core
from blokhus_common.secrets import DockerRegistrySecret
from pydantic import TypeAdapter

from . import _core, models

_CHECKPOINTS: TypeAdapter[list[models.CheckpointStatus]] = TypeAdapter(
    list[models.CheckpointStatus]
)
_TAGS: TypeAdapter[list[models.CheckpointTag]] = TypeAdapter(list[models.CheckpointTag])


async def list_checkpoints(
    *,
    metadata: Mapping[str, str | Sequence[str]] | None = None,
    project: str | None = None,
    config: models.ClientConfig | None = None,
) -> list[models.CheckpointStatus]:
    """List checkpoints whose source sandbox matches every metadata key, and is in
    `project` when set. `project` is available after the control-plane switch."""
    options = {
        "metadata": {
            key: _core.values(value) for key, value in (metadata or {}).items()
        },
        "project": project,
    }
    payload = await _core.client(config).list_checkpoints(
        pydantic_core.to_json(options), _core.headers()
    )
    return _CHECKPOINTS.validate_json(payload)


async def get_checkpoint(
    checkpoint_id: str, *, config: models.ClientConfig | None = None
) -> models.CheckpointStatus:
    """A retained checkpoint, as listed; one being deleted, or missing, is not found."""
    payload = await _core.client(config).get_checkpoint(checkpoint_id, _core.headers())
    return models.CheckpointStatus.model_validate_json(payload)


async def delete_checkpoint(
    checkpoint_id: str, *, config: models.ClientConfig | None = None
) -> None:
    """Delete a checkpoint: it can no longer be listed, forked or restored.

    Its storage is kept while a checkpoint captured after it still exists. A
    checkpoint a paused sandbox uses, or a checkpoint tag points to, is refused
    with a conflict.
    """
    await _core.client(config).delete_checkpoint(checkpoint_id, _core.headers())


async def set_checkpoint_tag(
    name: str,
    checkpoint_id: str,
    *,
    expected_checkpoint_id: str | None = None,
    ttl_seconds: int | None = None,
    config: models.ClientConfig | None = None,
) -> models.CheckpointTag:
    """Point your tag at your checkpoint, if set only from `expected_checkpoint_id`."""
    body = models.SetCheckpointTagRequest(
        checkpoint_id=checkpoint_id,
        expected_checkpoint_id=expected_checkpoint_id,
        **({} if ttl_seconds is None else {"ttl_seconds": ttl_seconds}),
    )
    payload = await _core.client(config).set_checkpoint_tag(
        name, body.model_dump_json(exclude_defaults=True).encode(), _core.headers()
    )
    return models.CheckpointTag.model_validate_json(payload)


async def get_checkpoint_tag(
    name: str, *, config: models.ClientConfig | None = None
) -> models.CheckpointTag:
    payload = await _core.client(config).get_checkpoint_tag(name, _core.headers())
    return models.CheckpointTag.model_validate_json(payload)


async def list_checkpoint_tags(
    *, prefix: str = "", config: models.ClientConfig | None = None
) -> list[models.CheckpointTag]:
    """Your tags whose name starts with `prefix`, by name."""
    payload = await _core.client(config).list_checkpoint_tags(prefix, _core.headers())
    return _TAGS.validate_json(payload)


async def delete_checkpoint_tag(
    name: str, *, config: models.ClientConfig | None = None
) -> None:
    await _core.client(config).delete_checkpoint_tag(name, _core.headers())


async def export_checkpoint(
    snapshot_id: str,
    *,
    image: str,
    format: models.CheckpointExportFormat | str = "oci",
    secret: DockerRegistrySecret | None = None,
    wait: bool = True,
    idempotency_key: str | None = None,
    config: models.ClientConfig | None = None,
) -> models.CheckpointExport:
    """Push a checkpoint's disk to `image` (`host/repo:tag`) as an OCI image.

    The image holds the layers of the image the sandbox started from and one layer
    of the files it wrote. `secret` must be able to push to `image`. With `wait`,
    returns once the export succeeded or failed; check `state`.
    """
    body = models.CheckpointExportRequest(
        format=models.CheckpointExportFormat(format), image=image, secret=secret
    )
    payload = await _core.client(config).export_checkpoint(
        snapshot_id,
        body.model_dump_json().encode(),
        idempotency_key,
        wait,
        _core.headers(),
    )
    return models.CheckpointExport.model_validate_json(payload)


async def get_checkpoint_export(
    snapshot_id: str, export_id: str, *, config: models.ClientConfig | None = None
) -> models.CheckpointExport:
    payload = await _core.client(config).get_checkpoint_export(
        snapshot_id, export_id, _core.headers()
    )
    return models.CheckpointExport.model_validate_json(payload)
