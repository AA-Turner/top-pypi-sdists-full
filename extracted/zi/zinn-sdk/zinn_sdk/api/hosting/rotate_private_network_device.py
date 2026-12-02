from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.private_network_issued_device import PrivateNetworkIssuedDevice
from ...types import Response


def _get_kwargs(
    seat_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/private-network/devices/{seat_id}/rotate".format(
            seat_id=quote(str(seat_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PrivateNetworkIssuedDevice | None:
    if response.status_code == 200:
        response_200 = PrivateNetworkIssuedDevice.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PrivateNetworkIssuedDevice]:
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
) -> Response[Error | PrivateNetworkIssuedDevice]:
    """Issue a fresh configuration for a device, invalidating the old one.

     Gated on `network.private.manage`. This is the answer to "I lost my configuration file": the
    previous keypair stops working the moment the gateway next syncs. The new `config` is likewise shown
    only once.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkIssuedDevice]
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
) -> Error | PrivateNetworkIssuedDevice | None:
    """Issue a fresh configuration for a device, invalidating the old one.

     Gated on `network.private.manage`. This is the answer to "I lost my configuration file": the
    previous keypair stops working the moment the gateway next syncs. The new `config` is likewise shown
    only once.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkIssuedDevice
    """

    return sync_detailed(
        seat_id=seat_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    seat_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PrivateNetworkIssuedDevice]:
    """Issue a fresh configuration for a device, invalidating the old one.

     Gated on `network.private.manage`. This is the answer to "I lost my configuration file": the
    previous keypair stops working the moment the gateway next syncs. The new `config` is likewise shown
    only once.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkIssuedDevice]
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
) -> Error | PrivateNetworkIssuedDevice | None:
    """Issue a fresh configuration for a device, invalidating the old one.

     Gated on `network.private.manage`. This is the answer to "I lost my configuration file": the
    previous keypair stops working the moment the gateway next syncs. The new `config` is likewise shown
    only once.

    Args:
        seat_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkIssuedDevice
    """

    return (
        await asyncio_detailed(
            seat_id=seat_id,
            client=client,
        )
    ).parsed
