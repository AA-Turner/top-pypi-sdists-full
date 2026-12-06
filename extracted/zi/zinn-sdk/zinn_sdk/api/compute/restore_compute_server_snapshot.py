from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    snapshot_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/snapshots/{snapshot_id}".format(
            server_id=quote(str(server_id), safe=""),
            snapshot_id=quote(str(snapshot_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeServer | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServer.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    snapshot_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServer | Error]:
    """Roll a server back to a snapshot.

     ⛔⛔ **The most destructive operation on this API, and more so than `rebuildComputeServer`.** A
    rebuild gives the customer the clean machine they asked for; a restore **overwrites the live disk**
    with an older one. Everything written since the snapshot is gone, the current state is not itself
    snapshotted first, and there is no undo at the provider or here.

    Refused on a snapshot that is not `ready` — an image still being written restores an incomplete
    disk, and the provider will happily start it. Requires `sites.view` and `sites.delete`, the same key
    as deleting a website, because the blast radius is the same: data the customer cannot get back.

    DAY-0170: `snapshotId` may also be one of the machine's automatic backups (an `id` from
    `restore_points` on `getComputeServerBackups`); a backup bound to another machine is refused like a
    foreign snapshot.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        snapshot_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        snapshot_id=snapshot_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    snapshot_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServer | Error | None:
    """Roll a server back to a snapshot.

     ⛔⛔ **The most destructive operation on this API, and more so than `rebuildComputeServer`.** A
    rebuild gives the customer the clean machine they asked for; a restore **overwrites the live disk**
    with an older one. Everything written since the snapshot is gone, the current state is not itself
    snapshotted first, and there is no undo at the provider or here.

    Refused on a snapshot that is not `ready` — an image still being written restores an incomplete
    disk, and the provider will happily start it. Requires `sites.view` and `sites.delete`, the same key
    as deleting a website, because the blast radius is the same: data the customer cannot get back.

    DAY-0170: `snapshotId` may also be one of the machine's automatic backups (an `id` from
    `restore_points` on `getComputeServerBackups`); a backup bound to another machine is refused like a
    foreign snapshot.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        snapshot_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return sync_detailed(
        server_id=server_id,
        snapshot_id=snapshot_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    snapshot_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServer | Error]:
    """Roll a server back to a snapshot.

     ⛔⛔ **The most destructive operation on this API, and more so than `rebuildComputeServer`.** A
    rebuild gives the customer the clean machine they asked for; a restore **overwrites the live disk**
    with an older one. Everything written since the snapshot is gone, the current state is not itself
    snapshotted first, and there is no undo at the provider or here.

    Refused on a snapshot that is not `ready` — an image still being written restores an incomplete
    disk, and the provider will happily start it. Requires `sites.view` and `sites.delete`, the same key
    as deleting a website, because the blast radius is the same: data the customer cannot get back.

    DAY-0170: `snapshotId` may also be one of the machine's automatic backups (an `id` from
    `restore_points` on `getComputeServerBackups`); a backup bound to another machine is refused like a
    foreign snapshot.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        snapshot_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        snapshot_id=snapshot_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    snapshot_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServer | Error | None:
    """Roll a server back to a snapshot.

     ⛔⛔ **The most destructive operation on this API, and more so than `rebuildComputeServer`.** A
    rebuild gives the customer the clean machine they asked for; a restore **overwrites the live disk**
    with an older one. Everything written since the snapshot is gone, the current state is not itself
    snapshotted first, and there is no undo at the provider or here.

    Refused on a snapshot that is not `ready` — an image still being written restores an incomplete
    disk, and the provider will happily start it. Requires `sites.view` and `sites.delete`, the same key
    as deleting a website, because the blast radius is the same: data the customer cannot get back.

    DAY-0170: `snapshotId` may also be one of the machine's automatic backups (an `id` from
    `restore_points` on `getComputeServerBackups`); a backup bound to another machine is refused like a
    foreign snapshot.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        snapshot_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            snapshot_id=snapshot_id,
            client=client,
        )
    ).parsed
