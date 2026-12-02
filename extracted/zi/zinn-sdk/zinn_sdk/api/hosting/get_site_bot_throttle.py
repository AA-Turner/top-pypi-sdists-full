from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_bot_throttle import SiteBotThrottle
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/bot-throttle".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteBotThrottle | None:
    if response.status_code == 200:
        response_200 = SiteBotThrottle.from_dict(response.json())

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
) -> Response[Error | SiteBotThrottle]:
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
) -> Response[Error | SiteBotThrottle]:
    """Get a site's crawler guard switch and whether it is turning crawlers away now.

     `enabled` is the site's own switch (on unless switched off). `active` is the current protection
    event, if any: when it started, until when it holds at least, whether our rule is on the site now
    (`applied`) and how many crawler requests it has turned away. `links` are the link shapes the guard
    covers; every other URL is untouched.

    `404` for a site that is not the caller's or is not on one of our servers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBotThrottle]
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
) -> Error | SiteBotThrottle | None:
    """Get a site's crawler guard switch and whether it is turning crawlers away now.

     `enabled` is the site's own switch (on unless switched off). `active` is the current protection
    event, if any: when it started, until when it holds at least, whether our rule is on the site now
    (`applied`) and how many crawler requests it has turned away. `links` are the link shapes the guard
    covers; every other URL is untouched.

    `404` for a site that is not the caller's or is not on one of our servers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBotThrottle
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteBotThrottle]:
    """Get a site's crawler guard switch and whether it is turning crawlers away now.

     `enabled` is the site's own switch (on unless switched off). `active` is the current protection
    event, if any: when it started, until when it holds at least, whether our rule is on the site now
    (`applied`) and how many crawler requests it has turned away. `links` are the link shapes the guard
    covers; every other URL is untouched.

    `404` for a site that is not the caller's or is not on one of our servers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteBotThrottle]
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
) -> Error | SiteBotThrottle | None:
    """Get a site's crawler guard switch and whether it is turning crawlers away now.

     `enabled` is the site's own switch (on unless switched off). `active` is the current protection
    event, if any: when it started, until when it holds at least, whether our rule is on the site now
    (`applied`) and how many crawler requests it has turned away. `links` are the link shapes the guard
    covers; every other URL is untouched.

    `404` for a site that is not the caller's or is not on one of our servers. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteBotThrottle
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
