from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_rename_status import SiteRenameStatus
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/rename-domain".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteRenameStatus | None:
    if response.status_code == 200:
        response_200 = SiteRenameStatus.from_dict(response.json())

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
) -> Response[Error | SiteRenameStatus]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteRenameStatus]:
    """What a site's running domain change is waiting for.

     Reads the site's rename saga. `waiting_for` is the new domain the saga is waiting to see pointed at
    the site (null when no change is waiting — none running, or one past its DNS wait), and `dns_record`
    is the record to add at the customer's DNS provider (null when nothing is waiting). The saga
    switches on its own as soon as the name reaches the site; nothing needs pressing again.
    `waiting_for_certificate` is the new domain while the saga secures its certificate: the site goes on
    serving its current address, with its current certificate, until the box presents one covering the
    new name, and only then switches. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRenameStatus]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteRenameStatus | None:
    """What a site's running domain change is waiting for.

     Reads the site's rename saga. `waiting_for` is the new domain the saga is waiting to see pointed at
    the site (null when no change is waiting — none running, or one past its DNS wait), and `dns_record`
    is the record to add at the customer's DNS provider (null when nothing is waiting). The saga
    switches on its own as soon as the name reaches the site; nothing needs pressing again.
    `waiting_for_certificate` is the new domain while the saga secures its certificate: the site goes on
    serving its current address, with its current certificate, until the box presents one covering the
    new name, and only then switches. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRenameStatus
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteRenameStatus]:
    """What a site's running domain change is waiting for.

     Reads the site's rename saga. `waiting_for` is the new domain the saga is waiting to see pointed at
    the site (null when no change is waiting — none running, or one past its DNS wait), and `dns_record`
    is the record to add at the customer's DNS provider (null when nothing is waiting). The saga
    switches on its own as soon as the name reaches the site; nothing needs pressing again.
    `waiting_for_certificate` is the new domain while the saga secures its certificate: the site goes on
    serving its current address, with its current certificate, until the box presents one covering the
    new name, and only then switches. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteRenameStatus]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteRenameStatus | None:
    """What a site's running domain change is waiting for.

     Reads the site's rename saga. `waiting_for` is the new domain the saga is waiting to see pointed at
    the site (null when no change is waiting — none running, or one past its DNS wait), and `dns_record`
    is the record to add at the customer's DNS provider (null when nothing is waiting). The saga
    switches on its own as soon as the name reaches the site; nothing needs pressing again.
    `waiting_for_certificate` is the new domain while the saga secures its certificate: the site goes on
    serving its current address, with its current certificate, until the box presents one covering the
    new name, and only then switches. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteRenameStatus
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
