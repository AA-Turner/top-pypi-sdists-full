import uuid
from collections.abc import Mapping, Sequence

import aiohttp
from blokhus_common.secrets import DockerRegistrySecret

from . import _transport, models
from ._generated import checkpoints_api as api
from ._wire import metadata_filter

# The server answers once the state changes, within this many seconds.
_EXPORT_WAIT_S = 20.0


async def list_checkpoints(
    *,
    metadata: Mapping[str, str | Sequence[str]] | None = None,
    client: aiohttp.ClientSession | None = None,
    config: models.ClientConfig | None = None,
) -> list[models.CheckpointStatus]:
    """List checkpoints whose source sandbox matches every metadata key.

    Older servers ignore the filter and return every checkpoint with empty
    metadata, so check each result's metadata before deleting it.
    """
    config = config if config is not None else models.ClientConfig()
    async with _transport.borrowed(client, config) as session:
        payload = await _transport.call(
            session,
            api.list_checkpoints(metadata=metadata_filter(metadata)),
            config=config,
            timeout=_transport.timeout(
                config.request_timeout_s, connect=config.connect_timeout_s
            ),
        )
    return models.CheckpointListResponse.model_validate_json(payload).checkpoints


async def delete_checkpoint(
    checkpoint_id: str,
    *,
    client: aiohttp.ClientSession | None = None,
    config: models.ClientConfig | None = None,
) -> None:
    """Delete a checkpoint: it can no longer be listed, forked or restored.

    Its storage is kept while a checkpoint captured after it still exists. A
    checkpoint a paused sandbox uses is refused with a conflict.
    """
    config = config if config is not None else models.ClientConfig()
    async with _transport.borrowed(client, config) as session:
        await _transport.call(
            session,
            api.delete_checkpoint(checkpoint_id=checkpoint_id),
            config=config,
            timeout=_transport.timeout(
                config.request_timeout_s, connect=config.connect_timeout_s
            ),
        )


async def export_checkpoint(
    snapshot_id: str,
    *,
    image: str,
    format: models.CheckpointExportFormat | str = "oci",
    secret: DockerRegistrySecret | None = None,
    wait: bool = True,
    idempotency_key: str | None = None,
    client: aiohttp.ClientSession | None = None,
    config: models.ClientConfig | None = None,
) -> models.CheckpointExport:
    """Push a checkpoint's disk to `image` (`host/repo:tag`) as an OCI image.

    The image holds the layers of the image the sandbox started from and one layer
    of the files it wrote. `secret` must be able to push to `image`. With `wait`,
    returns once the export succeeded or failed; check `state`.
    """
    config = config if config is not None else models.ClientConfig()
    body = models.CheckpointExportRequest(
        format=models.CheckpointExportFormat(format), image=image, secret=secret
    )
    async with _transport.borrowed(client, config) as session:
        payload = await _transport.call(
            session,
            api.export_checkpoint(
                checkpoint_id=snapshot_id,
                idempotency_key=idempotency_key or uuid.uuid4().hex,
                checkpoint_export_request=body.model_dump(mode="json"),
            ),
            config=config,
            timeout=_transport.timeout(
                config.request_timeout_s, connect=config.connect_timeout_s
            ),
        )
        export = models.CheckpointExport.model_validate_json(payload)
        while wait and export.state in {
            models.CheckpointExportState.PENDING,
            models.CheckpointExportState.RUNNING,
        }:
            payload = await _transport.call(
                session,
                api.get_checkpoint_export(
                    checkpoint_id=snapshot_id,
                    export_id=export.export_id,
                    wait=_EXPORT_WAIT_S,
                ),
                config=config,
                timeout=_transport.timeout(
                    config.request_timeout_s + _EXPORT_WAIT_S,
                    connect=config.connect_timeout_s,
                ),
            )
            export = models.CheckpointExport.model_validate_json(payload)
    return export


async def get_checkpoint_export(
    snapshot_id: str,
    export_id: str,
    *,
    client: aiohttp.ClientSession | None = None,
    config: models.ClientConfig | None = None,
) -> models.CheckpointExport:
    config = config if config is not None else models.ClientConfig()
    async with _transport.borrowed(client, config) as session:
        payload = await _transport.call(
            session,
            api.get_checkpoint_export(checkpoint_id=snapshot_id, export_id=export_id),
            config=config,
            timeout=_transport.timeout(
                config.request_timeout_s, connect=config.connect_timeout_s
            ),
        )
    return models.CheckpointExport.model_validate_json(payload)
