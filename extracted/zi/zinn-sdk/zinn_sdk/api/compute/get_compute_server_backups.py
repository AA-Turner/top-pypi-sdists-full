from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_backups import ComputeServerBackups
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/backups".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerBackups | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerBackups.from_dict(response.json())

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
) -> Response[ComputeServerBackups | Error]:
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
) -> Response[ComputeServerBackups | Error]:
    """A server's automatic backup arrangement.

     Whether the provider is backing this machine up, which tier it is on, when backups run and how many
    are kept.

    ⛔⛔ **Read `manageable` before rendering a control.** The two ranges differ: on the resold range the
    tier is readable and there is no verb to change it, so the honest surface is a statement and an
    upgrade route; on our own cloud it is a switch. A client that assumed it could always write would
    show half the estate a toggle that fails. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerBackups | Error]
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
) -> ComputeServerBackups | Error | None:
    """A server's automatic backup arrangement.

     Whether the provider is backing this machine up, which tier it is on, when backups run and how many
    are kept.

    ⛔⛔ **Read `manageable` before rendering a control.** The two ranges differ: on the resold range the
    tier is readable and there is no verb to change it, so the honest surface is a statement and an
    upgrade route; on our own cloud it is a switch. A client that assumed it could always write would
    show half the estate a toggle that fails. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerBackups | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerBackups | Error]:
    """A server's automatic backup arrangement.

     Whether the provider is backing this machine up, which tier it is on, when backups run and how many
    are kept.

    ⛔⛔ **Read `manageable` before rendering a control.** The two ranges differ: on the resold range the
    tier is readable and there is no verb to change it, so the honest surface is a statement and an
    upgrade route; on our own cloud it is a switch. A client that assumed it could always write would
    show half the estate a toggle that fails. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerBackups | Error]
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
) -> ComputeServerBackups | Error | None:
    """A server's automatic backup arrangement.

     Whether the provider is backing this machine up, which tier it is on, when backups run and how many
    are kept.

    ⛔⛔ **Read `manageable` before rendering a control.** The two ranges differ: on the resold range the
    tier is readable and there is no verb to change it, so the honest surface is a statement and an
    upgrade route; on our own cloud it is a switch. A client that assumed it could always write would
    show half the estate a toggle that fails. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerBackups | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
