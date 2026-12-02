from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_site_word_press_search_replace_response_200 import GetSiteWordPressSearchReplaceResponse200
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/search-replace".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetSiteWordPressSearchReplaceResponse200 | None:
    if response.status_code == 200:
        response_200 = GetSiteWordPressSearchReplaceResponse200.from_dict(response.json())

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
) -> Response[Error | GetSiteWordPressSearchReplaceResponse200]:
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
) -> Response[Error | GetSiteWordPressSearchReplaceResponse200]:
    """Whether a search and replace is running, and how the last one ended.

     P3-094. `running` is true while this site's rewrite is queued or running (its stored terms still
    exist). `last` is the newest finished rewrite in the past 7 days, from the activity row the workflow
    wrote: `outcome` `replaced` or `failed`, when, and the number of replacements wp-cli reported
    (`null` when it printed none or the run failed). Neither term is ever returned. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteWordPressSearchReplaceResponse200]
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
) -> Error | GetSiteWordPressSearchReplaceResponse200 | None:
    """Whether a search and replace is running, and how the last one ended.

     P3-094. `running` is true while this site's rewrite is queued or running (its stored terms still
    exist). `last` is the newest finished rewrite in the past 7 days, from the activity row the workflow
    wrote: `outcome` `replaced` or `failed`, when, and the number of replacements wp-cli reported
    (`null` when it printed none or the run failed). Neither term is ever returned. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteWordPressSearchReplaceResponse200
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetSiteWordPressSearchReplaceResponse200]:
    """Whether a search and replace is running, and how the last one ended.

     P3-094. `running` is true while this site's rewrite is queued or running (its stored terms still
    exist). `last` is the newest finished rewrite in the past 7 days, from the activity row the workflow
    wrote: `outcome` `replaced` or `failed`, when, and the number of replacements wp-cli reported
    (`null` when it printed none or the run failed). Neither term is ever returned. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetSiteWordPressSearchReplaceResponse200]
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
) -> Error | GetSiteWordPressSearchReplaceResponse200 | None:
    """Whether a search and replace is running, and how the last one ended.

     P3-094. `running` is true while this site's rewrite is queued or running (its stored terms still
    exist). `last` is the newest finished rewrite in the past 7 days, from the activity row the workflow
    wrote: `outcome` `replaced` or `failed`, when, and the number of replacements wp-cli reported
    (`null` when it printed none or the run failed). Neither term is ever returned. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetSiteWordPressSearchReplaceResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
