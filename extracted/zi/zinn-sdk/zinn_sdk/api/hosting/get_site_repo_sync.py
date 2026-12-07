from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_repo_sync import SiteRepoSync
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/repo/sync".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | SiteRepoSync | None:
    if response.status_code == 200:
        response_200 = SiteRepoSync.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | Error | SiteRepoSync]:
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
) -> Response[Any | Error | SiteRepoSync]:
    """Two-way sync settings, state and recent runs for a site.

     Whether this site's own files are committed back to its repository, where the sync currently stands,
    and the last runs. `available` is false when the customer has not connected their own account — two-
    way sync is free but only ever writes to a repository on an account the customer owns, so a pooled
    account of ours is never enough. `state` of `conflict` or `adopt` means the sync is HELD, waiting
    for the customer to choose; it is not an error and it will not clear itself. A 204 with no body
    means no repository is connected, so there is nothing to sync. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SiteRepoSync]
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
) -> Any | Error | SiteRepoSync | None:
    """Two-way sync settings, state and recent runs for a site.

     Whether this site's own files are committed back to its repository, where the sync currently stands,
    and the last runs. `available` is false when the customer has not connected their own account — two-
    way sync is free but only ever writes to a repository on an account the customer owns, so a pooled
    account of ours is never enough. `state` of `conflict` or `adopt` means the sync is HELD, waiting
    for the customer to choose; it is not an error and it will not clear itself. A 204 with no body
    means no repository is connected, so there is nothing to sync. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SiteRepoSync
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error | SiteRepoSync]:
    """Two-way sync settings, state and recent runs for a site.

     Whether this site's own files are committed back to its repository, where the sync currently stands,
    and the last runs. `available` is false when the customer has not connected their own account — two-
    way sync is free but only ever writes to a repository on an account the customer owns, so a pooled
    account of ours is never enough. `state` of `conflict` or `adopt` means the sync is HELD, waiting
    for the customer to choose; it is not an error and it will not clear itself. A 204 with no body
    means no repository is connected, so there is nothing to sync. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SiteRepoSync]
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
) -> Any | Error | SiteRepoSync | None:
    """Two-way sync settings, state and recent runs for a site.

     Whether this site's own files are committed back to its repository, where the sync currently stands,
    and the last runs. `available` is false when the customer has not connected their own account — two-
    way sync is free but only ever writes to a repository on an account the customer owns, so a pooled
    account of ours is never enough. `state` of `conflict` or `adopt` means the sync is HELD, waiting
    for the customer to choose; it is not an error and it will not clear itself. A 204 with no body
    means no repository is connected, so there is nothing to sync. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SiteRepoSync
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
