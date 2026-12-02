from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_region_move import ComputeServerRegionMove
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/region-move".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerRegionMove | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerRegionMove.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerRegionMove | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerRegionMove | Error]:
    """Read what moving a server to another city would involve.

     What the server page states before a server can be moved to another city: whether its supplier can
    carry it there (`carry`: `any_city`, `copy_first` or `none`; a dedicated machine is `none`), the
    other cities it could be rebuilt in, each marked `available` for this server's size now (`null` when
    the stock read is unknown), the server's current public addresses, that every one of them changes in
    a move (`addresses_change`), and how many days the old server is kept after a move
    (`old_server_hold_days`) so DNS can be re-pointed.

    Read-only: nothing is snapshotted, built or charged. Server moves open only after site moves are
    proven reliable, so `offered` is `false` and a movable server answers `blocked_reason:
    opens_after_site_moves`; the other reasons are `not_active`, `supplier_cannot_carry` and
    `no_other_city`. Locations are Zinn® location ids and cities are city names, never a supplier's
    token or name. A server the caller cannot see is a 404, the same as one that does not exist.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerRegionMove | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerRegionMove | Error | None:
    """Read what moving a server to another city would involve.

     What the server page states before a server can be moved to another city: whether its supplier can
    carry it there (`carry`: `any_city`, `copy_first` or `none`; a dedicated machine is `none`), the
    other cities it could be rebuilt in, each marked `available` for this server's size now (`null` when
    the stock read is unknown), the server's current public addresses, that every one of them changes in
    a move (`addresses_change`), and how many days the old server is kept after a move
    (`old_server_hold_days`) so DNS can be re-pointed.

    Read-only: nothing is snapshotted, built or charged. Server moves open only after site moves are
    proven reliable, so `offered` is `false` and a movable server answers `blocked_reason:
    opens_after_site_moves`; the other reasons are `not_active`, `supplier_cannot_carry` and
    `no_other_city`. Locations are Zinn® location ids and cities are city names, never a supplier's
    token or name. A server the caller cannot see is a 404, the same as one that does not exist.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerRegionMove | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerRegionMove | Error]:
    """Read what moving a server to another city would involve.

     What the server page states before a server can be moved to another city: whether its supplier can
    carry it there (`carry`: `any_city`, `copy_first` or `none`; a dedicated machine is `none`), the
    other cities it could be rebuilt in, each marked `available` for this server's size now (`null` when
    the stock read is unknown), the server's current public addresses, that every one of them changes in
    a move (`addresses_change`), and how many days the old server is kept after a move
    (`old_server_hold_days`) so DNS can be re-pointed.

    Read-only: nothing is snapshotted, built or charged. Server moves open only after site moves are
    proven reliable, so `offered` is `false` and a movable server answers `blocked_reason:
    opens_after_site_moves`; the other reasons are `not_active`, `supplier_cannot_carry` and
    `no_other_city`. Locations are Zinn® location ids and cities are city names, never a supplier's
    token or name. A server the caller cannot see is a 404, the same as one that does not exist.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerRegionMove | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerRegionMove | Error | None:
    """Read what moving a server to another city would involve.

     What the server page states before a server can be moved to another city: whether its supplier can
    carry it there (`carry`: `any_city`, `copy_first` or `none`; a dedicated machine is `none`), the
    other cities it could be rebuilt in, each marked `available` for this server's size now (`null` when
    the stock read is unknown), the server's current public addresses, that every one of them changes in
    a move (`addresses_change`), and how many days the old server is kept after a move
    (`old_server_hold_days`) so DNS can be re-pointed.

    Read-only: nothing is snapshotted, built or charged. Server moves open only after site moves are
    proven reliable, so `offered` is `false` and a movable server answers `blocked_reason:
    opens_after_site_moves`; the other reasons are `not_active`, `supplier_cannot_carry` and
    `no_other_city`. Locations are Zinn® location ids and cities are city names, never a supplier's
    token or name. A server the caller cannot see is a 404, the same as one that does not exist.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerRegionMove | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
