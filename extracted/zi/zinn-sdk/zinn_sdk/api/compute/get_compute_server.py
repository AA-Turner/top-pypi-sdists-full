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
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}".format(
            server_id=quote(str(server_id), safe=""),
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
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServer | Error]:
    """Get one server, with the provider's live state merged in.

     One machine, refreshed against the provider. The refresh is best-effort and never fails the screen:
    the row is what we know, the merge is an improvement on it, and a `503` on a detail page would hide
    a server the customer owns.

    `power_state` has six values rather than two, and the four extra ones are the whole point — a
    machine mid-transition is not "on". A `stopping` server rendered as running with an enabled Stop
    button is a customer pressing Stop twice and filing a ticket, and an unread state rendered as "off"
    is worse: it invites a Start on a machine that is already running. `unknown` is the honest answer
    when the provider stated none and is never collapsed into `off`. A client polls on the three
    transitional values and on `status: provisioning`.

    `404` for a server that is not the caller's or does not exist — the tenancy boundary of this surface
    is our own rows, and out-of-scope and nonexistent give the same answer on purpose. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
) -> ComputeServer | Error | None:
    """Get one server, with the provider's live state merged in.

     One machine, refreshed against the provider. The refresh is best-effort and never fails the screen:
    the row is what we know, the merge is an improvement on it, and a `503` on a detail page would hide
    a server the customer owns.

    `power_state` has six values rather than two, and the four extra ones are the whole point — a
    machine mid-transition is not "on". A `stopping` server rendered as running with an enabled Stop
    button is a customer pressing Stop twice and filing a ticket, and an unread state rendered as "off"
    is worse: it invites a Start on a machine that is already running. `unknown` is the honest answer
    when the provider stated none and is never collapsed into `off`. A client polls on the three
    transitional values and on `status: provisioning`.

    `404` for a server that is not the caller's or does not exist — the tenancy boundary of this surface
    is our own rows, and out-of-scope and nonexistent give the same answer on purpose. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServer | Error]:
    """Get one server, with the provider's live state merged in.

     One machine, refreshed against the provider. The refresh is best-effort and never fails the screen:
    the row is what we know, the merge is an improvement on it, and a `503` on a detail page would hide
    a server the customer owns.

    `power_state` has six values rather than two, and the four extra ones are the whole point — a
    machine mid-transition is not "on". A `stopping` server rendered as running with an enabled Stop
    button is a customer pressing Stop twice and filing a ticket, and an unread state rendered as "off"
    is worse: it invites a Start on a machine that is already running. `unknown` is the honest answer
    when the provider stated none and is never collapsed into `off`. A client polls on the three
    transitional values and on `status: provisioning`.

    `404` for a server that is not the caller's or does not exist — the tenancy boundary of this surface
    is our own rows, and out-of-scope and nonexistent give the same answer on purpose. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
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
) -> ComputeServer | Error | None:
    """Get one server, with the provider's live state merged in.

     One machine, refreshed against the provider. The refresh is best-effort and never fails the screen:
    the row is what we know, the merge is an improvement on it, and a `503` on a detail page would hide
    a server the customer owns.

    `power_state` has six values rather than two, and the four extra ones are the whole point — a
    machine mid-transition is not "on". A `stopping` server rendered as running with an enabled Stop
    button is a customer pressing Stop twice and filing a ticket, and an unread state rendered as "off"
    is worse: it invites a Start on a machine that is already running. `unknown` is the honest answer
    when the provider stated none and is never collapsed into `off`. A client polls on the three
    transitional values and on `status: provisioning`.

    `404` for a server that is not the caller's or does not exist — the tenancy boundary of this surface
    is our own rows, and out-of-scope and nonexistent give the same answer on purpose. Requires
    `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        )
    ).parsed
