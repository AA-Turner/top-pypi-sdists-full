from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_sites import ComputeServerSites
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/sites".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerSites | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerSites.from_dict(response.json())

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
) -> Response[ComputeServerSites | Error]:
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
) -> Response[ComputeServerSites | Error]:
    """The sites on one of your servers, and whether another one fits.

     Lists the organisation's sites placed on this server and answers, from a live reading, whether a new
    site can be deployed onto it. `can_deploy` is false with a machine `refusal` code (`not_managed`,
    `not_operable`, `disk_full`, `low_memory`, `capacity_unknown`, `not_in_good_standing`) the dashboard
    turns into words per locale. `capacity` is `null` when the server is not managed by the platform.
    `applications` and `php_versions` are the choices a deploy accepts. A site's `can_move_back` is true
    while its move onto this server is inside the seven-day hold; moving it back is
    `rollbackSiteOwnVps`. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSites | Error]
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
) -> ComputeServerSites | Error | None:
    """The sites on one of your servers, and whether another one fits.

     Lists the organisation's sites placed on this server and answers, from a live reading, whether a new
    site can be deployed onto it. `can_deploy` is false with a machine `refusal` code (`not_managed`,
    `not_operable`, `disk_full`, `low_memory`, `capacity_unknown`, `not_in_good_standing`) the dashboard
    turns into words per locale. `capacity` is `null` when the server is not managed by the platform.
    `applications` and `php_versions` are the choices a deploy accepts. A site's `can_move_back` is true
    while its move onto this server is inside the seven-day hold; moving it back is
    `rollbackSiteOwnVps`. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSites | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerSites | Error]:
    """The sites on one of your servers, and whether another one fits.

     Lists the organisation's sites placed on this server and answers, from a live reading, whether a new
    site can be deployed onto it. `can_deploy` is false with a machine `refusal` code (`not_managed`,
    `not_operable`, `disk_full`, `low_memory`, `capacity_unknown`, `not_in_good_standing`) the dashboard
    turns into words per locale. `capacity` is `null` when the server is not managed by the platform.
    `applications` and `php_versions` are the choices a deploy accepts. A site's `can_move_back` is true
    while its move onto this server is inside the seven-day hold; moving it back is
    `rollbackSiteOwnVps`. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSites | Error]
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
) -> ComputeServerSites | Error | None:
    """The sites on one of your servers, and whether another one fits.

     Lists the organisation's sites placed on this server and answers, from a live reading, whether a new
    site can be deployed onto it. `can_deploy` is false with a machine `refusal` code (`not_managed`,
    `not_operable`, `disk_full`, `low_memory`, `capacity_unknown`, `not_in_good_standing`) the dashboard
    turns into words per locale. `capacity` is `null` when the server is not managed by the platform.
    `applications` and `php_versions` are the choices a deploy accepts. A site's `can_move_back` is true
    while its move onto this server is inside the seven-day hold; moving it back is
    `rollbackSiteOwnVps`. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSites | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
