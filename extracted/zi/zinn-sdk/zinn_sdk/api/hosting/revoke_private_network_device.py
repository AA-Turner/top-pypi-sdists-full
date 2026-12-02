from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.private_network_device import PrivateNetworkDevice
from ...types import Response


def _get_kwargs(
    seat_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/private-network/devices/{seat_id}".format(
            seat_id=quote(str(seat_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PrivateNetworkDevice | None:
    if response.status_code == 200:
        response_200 = PrivateNetworkDevice.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PrivateNetworkDevice]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PrivateNetworkDevice]:
    """Revoke a device.

     Gated on `network.private.manage`. The row is kept, marked revoked, so the revocation can be
    evidenced later — a revocation nobody can point at is not much of a control.

    ⚠️ Access stops when the gateway next syncs its peer set, not at the instant this returns. The
    dashboard says so rather than implying otherwise.

    404 rather than 403 for a device in another tenant — a 403 would confirm it exists.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkDevice]
    """

    kwargs = _get_kwargs(
        seat_id=seat_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PrivateNetworkDevice | None:
    """Revoke a device.

     Gated on `network.private.manage`. The row is kept, marked revoked, so the revocation can be
    evidenced later — a revocation nobody can point at is not much of a control.

    ⚠️ Access stops when the gateway next syncs its peer set, not at the instant this returns. The
    dashboard says so rather than implying otherwise.

    404 rather than 403 for a device in another tenant — a 403 would confirm it exists.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkDevice
    """

    return sync_detailed(
        seat_id=seat_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PrivateNetworkDevice]:
    """Revoke a device.

     Gated on `network.private.manage`. The row is kept, marked revoked, so the revocation can be
    evidenced later — a revocation nobody can point at is not much of a control.

    ⚠️ Access stops when the gateway next syncs its peer set, not at the instant this returns. The
    dashboard says so rather than implying otherwise.

    404 rather than 403 for a device in another tenant — a 403 would confirm it exists.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkDevice]
    """

    kwargs = _get_kwargs(
        seat_id=seat_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PrivateNetworkDevice | None:
    """Revoke a device.

     Gated on `network.private.manage`. The row is kept, marked revoked, so the revocation can be
    evidenced later — a revocation nobody can point at is not much of a control.

    ⚠️ Access stops when the gateway next syncs its peer set, not at the instant this returns. The
    dashboard says so rather than implying otherwise.

    404 rather than 403 for a device in another tenant — a 403 would confirm it exists.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkDevice
    """

    return (
        await asyncio_detailed(
            seat_id=seat_id,
            client=client,
        )
    ).parsed
