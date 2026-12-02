from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_floating_ip import ComputeFloatingIp
from ...models.compute_floating_ip_request import ComputeFloatingIpRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeFloatingIpRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/floating-ips".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeFloatingIp | Error | None:
    if response.status_code == 201:
        response_201 = ComputeFloatingIp.from_dict(response.json())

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
) -> Response[ComputeFloatingIp | Error]:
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
    body: ComputeFloatingIpRequest,
) -> Response[ComputeFloatingIp | Error]:
    """Reserve a floating IP and route it to a server.

     ⛔ **Chargeable.** The address's monthly price is folded into the machine's hourly rate from the next
    hour and stays there until it is released, so it is only offered on pay-by-the-hour machines. Quote
    it first with `quoteComputeServerFloatingIp`.

    The machine does not answer on the address until its operating system is told the address exists; a
    client shows the commands beside the address. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeFloatingIpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeFloatingIp | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeFloatingIpRequest,
) -> ComputeFloatingIp | Error | None:
    """Reserve a floating IP and route it to a server.

     ⛔ **Chargeable.** The address's monthly price is folded into the machine's hourly rate from the next
    hour and stays there until it is released, so it is only offered on pay-by-the-hour machines. Quote
    it first with `quoteComputeServerFloatingIp`.

    The machine does not answer on the address until its operating system is told the address exists; a
    client shows the commands beside the address. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeFloatingIpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeFloatingIp | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeFloatingIpRequest,
) -> Response[ComputeFloatingIp | Error]:
    """Reserve a floating IP and route it to a server.

     ⛔ **Chargeable.** The address's monthly price is folded into the machine's hourly rate from the next
    hour and stays there until it is released, so it is only offered on pay-by-the-hour machines. Quote
    it first with `quoteComputeServerFloatingIp`.

    The machine does not answer on the address until its operating system is told the address exists; a
    client shows the commands beside the address. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeFloatingIpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeFloatingIp | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeFloatingIpRequest,
) -> ComputeFloatingIp | Error | None:
    """Reserve a floating IP and route it to a server.

     ⛔ **Chargeable.** The address's monthly price is folded into the machine's hourly rate from the next
    hour and stays there until it is released, so it is only offered on pay-by-the-hour machines. Quote
    it first with `quoteComputeServerFloatingIp`.

    The machine does not answer on the address until its operating system is told the address exists; a
    client shows the commands beside the address. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeFloatingIpRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeFloatingIp | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
