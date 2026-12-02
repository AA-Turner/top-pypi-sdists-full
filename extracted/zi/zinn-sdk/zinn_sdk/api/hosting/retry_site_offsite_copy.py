from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_offsite import SiteOffsite
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    copy_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/offsite/copies/{copy_id}/retry".format(
            site_id=quote(str(site_id), safe=""),
            copy_id=quote(str(copy_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteOffsite | None:
    if response.status_code == 202:
        response_202 = SiteOffsite.from_dict(response.json())

        return response_202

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteOffsite]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    copy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteOffsite]:
    """Try a failed copy again.

     Resets a `failed` copy so the next sweep retries it. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        copy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOffsite]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        copy_id=copy_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    copy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteOffsite | None:
    """Try a failed copy again.

     Resets a `failed` copy so the next sweep retries it. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        copy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOffsite
    """

    return sync_detailed(
        site_id=site_id,
        copy_id=copy_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    copy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteOffsite]:
    """Try a failed copy again.

     Resets a `failed` copy so the next sweep retries it. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        copy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOffsite]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        copy_id=copy_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    copy_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteOffsite | None:
    """Try a failed copy again.

     Resets a `failed` copy so the next sweep retries it. Requires `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        copy_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOffsite
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            copy_id=copy_id,
            client=client,
        )
    ).parsed
