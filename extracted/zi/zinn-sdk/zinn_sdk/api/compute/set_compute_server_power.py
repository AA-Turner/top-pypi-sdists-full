from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_power_request import ComputePowerRequest
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputePowerRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/power".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    *,
    client: AuthenticatedClient | Client,
    body: ComputePowerRequest,
) -> Response[ComputeServer | Error]:
    """Start, stop or reboot a server.

     Asks the provider to change the machine's power state and returns the server's whole new state,
    which the client writes straight into its cache.

    ⛔ **The answer carries the transitional state, never the destination.** Power at the provider is
    asynchronous — the request is accepted long before the machine is up — so writing `on` the instant
    Start is accepted would be a dashboard asserting an observation it never made. The engine answers
    `starting`, the detail screen begins polling on that, and nothing in between ever renders the old
    state as if the button had done nothing.

    `404` for a server that is not the caller's; `422` for a machine that is not `active`. Requires
    `sites.view` **and** `sites.restart`, which is already the "make this thing stop and start again"
    authority.

    ⛔ **`422` (`refusal.compute.trafficCapStart`) for `start` or `reboot` on a machine the traffic cap
    powered off**: it would run straight back past its line and be stopped again. Buying extra traffic
    starts it; so does the confirmed monthly reset (two valid readings under the line). `stop` is always
    allowed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputePowerRequest): What to do to the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: ComputePowerRequest,
) -> ComputeServer | Error | None:
    """Start, stop or reboot a server.

     Asks the provider to change the machine's power state and returns the server's whole new state,
    which the client writes straight into its cache.

    ⛔ **The answer carries the transitional state, never the destination.** Power at the provider is
    asynchronous — the request is accepted long before the machine is up — so writing `on` the instant
    Start is accepted would be a dashboard asserting an observation it never made. The engine answers
    `starting`, the detail screen begins polling on that, and nothing in between ever renders the old
    state as if the button had done nothing.

    `404` for a server that is not the caller's; `422` for a machine that is not `active`. Requires
    `sites.view` **and** `sites.restart`, which is already the "make this thing stop and start again"
    authority.

    ⛔ **`422` (`refusal.compute.trafficCapStart`) for `start` or `reboot` on a machine the traffic cap
    powered off**: it would run straight back past its line and be stopped again. Buying extra traffic
    starts it; so does the confirmed monthly reset (two valid readings under the line). `stop` is always
    allowed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputePowerRequest): What to do to the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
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
    body: ComputePowerRequest,
) -> Response[ComputeServer | Error]:
    """Start, stop or reboot a server.

     Asks the provider to change the machine's power state and returns the server's whole new state,
    which the client writes straight into its cache.

    ⛔ **The answer carries the transitional state, never the destination.** Power at the provider is
    asynchronous — the request is accepted long before the machine is up — so writing `on` the instant
    Start is accepted would be a dashboard asserting an observation it never made. The engine answers
    `starting`, the detail screen begins polling on that, and nothing in between ever renders the old
    state as if the button had done nothing.

    `404` for a server that is not the caller's; `422` for a machine that is not `active`. Requires
    `sites.view` **and** `sites.restart`, which is already the "make this thing stop and start again"
    authority.

    ⛔ **`422` (`refusal.compute.trafficCapStart`) for `start` or `reboot` on a machine the traffic cap
    powered off**: it would run straight back past its line and be stopped again. Buying extra traffic
    starts it; so does the confirmed monthly reset (two valid readings under the line). `stop` is always
    allowed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputePowerRequest): What to do to the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
    body: ComputePowerRequest,
) -> ComputeServer | Error | None:
    """Start, stop or reboot a server.

     Asks the provider to change the machine's power state and returns the server's whole new state,
    which the client writes straight into its cache.

    ⛔ **The answer carries the transitional state, never the destination.** Power at the provider is
    asynchronous — the request is accepted long before the machine is up — so writing `on` the instant
    Start is accepted would be a dashboard asserting an observation it never made. The engine answers
    `starting`, the detail screen begins polling on that, and nothing in between ever renders the old
    state as if the button had done nothing.

    `404` for a server that is not the caller's; `422` for a machine that is not `active`. Requires
    `sites.view` **and** `sites.restart`, which is already the "make this thing stop and start again"
    authority.

    ⛔ **`422` (`refusal.compute.trafficCapStart`) for `start` or `reboot` on a machine the traffic cap
    powered off**: it would run straight back past its line and be stopped again. Buying extra traffic
    starts it; so does the confirmed monthly reset (two valid readings under the line). `stop` is always
    allowed.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputePowerRequest): What to do to the machine.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
