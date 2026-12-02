from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_health import ComputeServerHealth
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/health".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerHealth | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerHealth.from_dict(response.json())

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
) -> Response[ComputeServerHealth | Error]:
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
) -> Response[ComputeServerHealth | Error]:
    """Read a server's hardware and live resource usage.

     What the machine is made of - cores, memory, disk, operating system - and how hard it is working
    right now: CPU, memory, disk and this month's bandwidth. Read live from the provider on every call
    and never stored, for the same reason the renewal is: a cached CPU reading is stale the moment it is
    written, and a customer looking at a usage gauge is asking about now.

    Every usage figure is `-1` when the provider did not answer, which is **not** the same as zero. A
    client must render the difference: `0%` says the machine is idle, `-1` says we could not ask. Memory
    and disk are byte counts with both halves of the ratio, so a screen can say "224 MB of 1 GB" rather
    than only a percentage.

    `power_state` is the provider's own word (`running`, `shut off`), carried verbatim and never rounded
    to a boolean.

    This response deliberately carries **no hostname**. The provider also states the guest hostname and
    the physical KVM host; both name our supplier and are never exposed to a customer. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerHealth | Error]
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
) -> ComputeServerHealth | Error | None:
    """Read a server's hardware and live resource usage.

     What the machine is made of - cores, memory, disk, operating system - and how hard it is working
    right now: CPU, memory, disk and this month's bandwidth. Read live from the provider on every call
    and never stored, for the same reason the renewal is: a cached CPU reading is stale the moment it is
    written, and a customer looking at a usage gauge is asking about now.

    Every usage figure is `-1` when the provider did not answer, which is **not** the same as zero. A
    client must render the difference: `0%` says the machine is idle, `-1` says we could not ask. Memory
    and disk are byte counts with both halves of the ratio, so a screen can say "224 MB of 1 GB" rather
    than only a percentage.

    `power_state` is the provider's own word (`running`, `shut off`), carried verbatim and never rounded
    to a boolean.

    This response deliberately carries **no hostname**. The provider also states the guest hostname and
    the physical KVM host; both name our supplier and are never exposed to a customer. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerHealth | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerHealth | Error]:
    """Read a server's hardware and live resource usage.

     What the machine is made of - cores, memory, disk, operating system - and how hard it is working
    right now: CPU, memory, disk and this month's bandwidth. Read live from the provider on every call
    and never stored, for the same reason the renewal is: a cached CPU reading is stale the moment it is
    written, and a customer looking at a usage gauge is asking about now.

    Every usage figure is `-1` when the provider did not answer, which is **not** the same as zero. A
    client must render the difference: `0%` says the machine is idle, `-1` says we could not ask. Memory
    and disk are byte counts with both halves of the ratio, so a screen can say "224 MB of 1 GB" rather
    than only a percentage.

    `power_state` is the provider's own word (`running`, `shut off`), carried verbatim and never rounded
    to a boolean.

    This response deliberately carries **no hostname**. The provider also states the guest hostname and
    the physical KVM host; both name our supplier and are never exposed to a customer. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerHealth | Error]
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
) -> ComputeServerHealth | Error | None:
    """Read a server's hardware and live resource usage.

     What the machine is made of - cores, memory, disk, operating system - and how hard it is working
    right now: CPU, memory, disk and this month's bandwidth. Read live from the provider on every call
    and never stored, for the same reason the renewal is: a cached CPU reading is stale the moment it is
    written, and a customer looking at a usage gauge is asking about now.

    Every usage figure is `-1` when the provider did not answer, which is **not** the same as zero. A
    client must render the difference: `0%` says the machine is idle, `-1` says we could not ask. Memory
    and disk are byte counts with both halves of the ratio, so a screen can say "224 MB of 1 GB" rather
    than only a percentage.

    `power_state` is the provider's own word (`running`, `shut off`), carried verbatim and never rounded
    to a boolean.

    This response deliberately carries **no hostname**. The provider also states the guest hostname and
    the physical KVM host; both name our supplier and are never exposed to a customer. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerHealth | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
