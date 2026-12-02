from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.private_network_device_create import PrivateNetworkDeviceCreate
from ...models.private_network_issued_device import PrivateNetworkIssuedDevice
from ...types import Response


def _get_kwargs(
    *,
    body: PrivateNetworkDeviceCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/private-network/devices",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PrivateNetworkIssuedDevice | None:
    if response.status_code == 201:
        response_201 = PrivateNetworkIssuedDevice.from_dict(response.json())

        return response_201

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
    *,
    client: AuthenticatedClient | Client,
    body: PrivateNetworkDeviceCreate,
) -> Response[Error | PrivateNetworkIssuedDevice]:
    """Enrol a device and return its configuration once.

     Gated on `network.private.manage` in addition to `sites.view`.

    ⛔⛔ **The `config` in the response is shown ONCE and can never be retrieved again.** The private key
    is generated in memory and is never stored — not in the database and not in Vault — so there is no
    endpoint that could return it a second time. A customer who loses it rotates the device, which is
    the correct handling of a lost secret.

    422 when the device allowance is spent, when the label is blank, or when the organisation's
    dedicated address has not finished being assigned.

    Args:
        body (PrivateNetworkDeviceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkIssuedDevice]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PrivateNetworkDeviceCreate,
) -> Error | PrivateNetworkIssuedDevice | None:
    """Enrol a device and return its configuration once.

     Gated on `network.private.manage` in addition to `sites.view`.

    ⛔⛔ **The `config` in the response is shown ONCE and can never be retrieved again.** The private key
    is generated in memory and is never stored — not in the database and not in Vault — so there is no
    endpoint that could return it a second time. A customer who loses it rotates the device, which is
    the correct handling of a lost secret.

    422 when the device allowance is spent, when the label is blank, or when the organisation's
    dedicated address has not finished being assigned.

    Args:
        body (PrivateNetworkDeviceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkIssuedDevice
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PrivateNetworkDeviceCreate,
) -> Response[Error | PrivateNetworkIssuedDevice]:
    """Enrol a device and return its configuration once.

     Gated on `network.private.manage` in addition to `sites.view`.

    ⛔⛔ **The `config` in the response is shown ONCE and can never be retrieved again.** The private key
    is generated in memory and is never stored — not in the database and not in Vault — so there is no
    endpoint that could return it a second time. A customer who loses it rotates the device, which is
    the correct handling of a lost secret.

    422 when the device allowance is spent, when the label is blank, or when the organisation's
    dedicated address has not finished being assigned.

    Args:
        body (PrivateNetworkDeviceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrivateNetworkIssuedDevice]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PrivateNetworkDeviceCreate,
) -> Error | PrivateNetworkIssuedDevice | None:
    """Enrol a device and return its configuration once.

     Gated on `network.private.manage` in addition to `sites.view`.

    ⛔⛔ **The `config` in the response is shown ONCE and can never be retrieved again.** The private key
    is generated in memory and is never stored — not in the database and not in Vault — so there is no
    endpoint that could return it a second time. A customer who loses it rotates the device, which is
    the correct handling of a lost secret.

    422 when the device allowance is spent, when the label is blank, or when the organisation's
    dedicated address has not finished being assigned.

    Args:
        body (PrivateNetworkDeviceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrivateNetworkIssuedDevice
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
