from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_volume import ComputeVolume
from ...models.compute_volume_size_request import ComputeVolumeSizeRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    volume_id: UUID,
    *,
    body: ComputeVolumeSizeRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/compute/servers/{server_id}/volumes/{volume_id}".format(
            server_id=quote(str(server_id), safe=""),
            volume_id=quote(str(volume_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeVolume | Error | None:
    if response.status_code == 200:
        response_200 = ComputeVolume.from_dict(response.json())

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
) -> Response[ComputeVolume | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    volume_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeVolumeSizeRequest,
) -> Response[ComputeVolume | Error]:
    """Grow a volume.

     ⛔ **Chargeable, and grow-only**: a smaller or equal size is refused
    `refusal.compute.volumeGrowOnly`. The bill moves by the difference between the old and new monthly
    price. The filesystem inside is not grown; a client shows the command. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        volume_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeVolumeSizeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeVolume | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        volume_id=volume_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    volume_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeVolumeSizeRequest,
) -> ComputeVolume | Error | None:
    """Grow a volume.

     ⛔ **Chargeable, and grow-only**: a smaller or equal size is refused
    `refusal.compute.volumeGrowOnly`. The bill moves by the difference between the old and new monthly
    price. The filesystem inside is not grown; a client shows the command. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        volume_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeVolumeSizeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeVolume | Error
    """

    return sync_detailed(
        server_id=server_id,
        volume_id=volume_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    volume_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeVolumeSizeRequest,
) -> Response[ComputeVolume | Error]:
    """Grow a volume.

     ⛔ **Chargeable, and grow-only**: a smaller or equal size is refused
    `refusal.compute.volumeGrowOnly`. The bill moves by the difference between the old and new monthly
    price. The filesystem inside is not grown; a client shows the command. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        volume_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeVolumeSizeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeVolume | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        volume_id=volume_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    volume_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeVolumeSizeRequest,
) -> ComputeVolume | Error | None:
    """Grow a volume.

     ⛔ **Chargeable, and grow-only**: a smaller or equal size is refused
    `refusal.compute.volumeGrowOnly`. The bill moves by the difference between the old and new monthly
    price. The filesystem inside is not grown; a client shows the command. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        volume_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeVolumeSizeRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeVolume | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            volume_id=volume_id,
            client=client,
            body=body,
        )
    ).parsed
