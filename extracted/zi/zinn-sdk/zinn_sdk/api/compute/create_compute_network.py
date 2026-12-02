from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_create_network_request import ComputeCreateNetworkRequest
from ...models.compute_private_network import ComputePrivateNetwork
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: ComputeCreateNetworkRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/networks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputePrivateNetwork | Error | None:
    if response.status_code == 201:
        response_201 = ComputePrivateNetwork.from_dict(response.json())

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
) -> Response[ComputePrivateNetwork | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeCreateNetworkRequest,
) -> Response[ComputePrivateNetwork | Error]:
    """Create a private network from a server.

     The network is created in the server's region and the server joins it. Ranges must be a private IPv4
    block between a /8 and a /24, outside 10.42.0.0/16 and 10.43.0.0/16. No charge. Requires
    `sites.restart`.

    Args:
        body (ComputeCreateNetworkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputePrivateNetwork | Error]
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
    body: ComputeCreateNetworkRequest,
) -> ComputePrivateNetwork | Error | None:
    """Create a private network from a server.

     The network is created in the server's region and the server joins it. Ranges must be a private IPv4
    block between a /8 and a /24, outside 10.42.0.0/16 and 10.43.0.0/16. No charge. Requires
    `sites.restart`.

    Args:
        body (ComputeCreateNetworkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputePrivateNetwork | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeCreateNetworkRequest,
) -> Response[ComputePrivateNetwork | Error]:
    """Create a private network from a server.

     The network is created in the server's region and the server joins it. Ranges must be a private IPv4
    block between a /8 and a /24, outside 10.42.0.0/16 and 10.43.0.0/16. No charge. Requires
    `sites.restart`.

    Args:
        body (ComputeCreateNetworkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputePrivateNetwork | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeCreateNetworkRequest,
) -> ComputePrivateNetwork | Error | None:
    """Create a private network from a server.

     The network is created in the server's region and the server joins it. Ranges must be a private IPv4
    block between a /8 and a /24, outside 10.42.0.0/16 and 10.43.0.0/16. No charge. Requires
    `sites.restart`.

    Args:
        body (ComputeCreateNetworkRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputePrivateNetwork | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
