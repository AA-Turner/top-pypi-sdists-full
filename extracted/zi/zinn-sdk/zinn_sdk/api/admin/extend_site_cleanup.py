from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.extend_site_cleanup_response_200 import ExtendSiteCleanupResponse200
from ...types import Response


def _get_kwargs(
    cleanup_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/site-cleanup/{cleanup_id}/extend".format(
            cleanup_id=quote(str(cleanup_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ExtendSiteCleanupResponse200 | None:
    if response.status_code == 200:
        response_200 = ExtendSiteCleanupResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ExtendSiteCleanupResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    cleanup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ExtendSiteCleanupResponse200]:
    """Push one open clean-up's removal back 30 days (staff, audited).

     Works on an abandoned-site clean-up or an ended-subscription clean-up (the `id` from `scheduled`).
    Adds 30 days to the derived removal date each call. Requires `sites.delete`; audit-logged on the
    platform, never in the customer's own feed.

    Args:
        cleanup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtendSiteCleanupResponse200]
    """

    kwargs = _get_kwargs(
        cleanup_id=cleanup_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    cleanup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ExtendSiteCleanupResponse200 | None:
    """Push one open clean-up's removal back 30 days (staff, audited).

     Works on an abandoned-site clean-up or an ended-subscription clean-up (the `id` from `scheduled`).
    Adds 30 days to the derived removal date each call. Requires `sites.delete`; audit-logged on the
    platform, never in the customer's own feed.

    Args:
        cleanup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtendSiteCleanupResponse200
    """

    return sync_detailed(
        cleanup_id=cleanup_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    cleanup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ExtendSiteCleanupResponse200]:
    """Push one open clean-up's removal back 30 days (staff, audited).

     Works on an abandoned-site clean-up or an ended-subscription clean-up (the `id` from `scheduled`).
    Adds 30 days to the derived removal date each call. Requires `sites.delete`; audit-logged on the
    platform, never in the customer's own feed.

    Args:
        cleanup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtendSiteCleanupResponse200]
    """

    kwargs = _get_kwargs(
        cleanup_id=cleanup_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    cleanup_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ExtendSiteCleanupResponse200 | None:
    """Push one open clean-up's removal back 30 days (staff, audited).

     Works on an abandoned-site clean-up or an ended-subscription clean-up (the `id` from `scheduled`).
    Adds 30 days to the derived removal date each call. Requires `sites.delete`; audit-logged on the
    platform, never in the customer's own feed.

    Args:
        cleanup_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtendSiteCleanupResponse200
    """

    return (
        await asyncio_detailed(
            cleanup_id=cleanup_id,
            client=client,
        )
    ).parsed
