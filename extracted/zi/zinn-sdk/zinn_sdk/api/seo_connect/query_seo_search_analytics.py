from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_search_analytics_query import SeoSearchAnalyticsQuery
from ...types import Response


def _get_kwargs(
    *,
    body: SeoSearchAnalyticsQuery,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/google/search-analytics",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoSearchAnalyticsQuery,
) -> Response[Error]:
    """Search Console clicks, impressions, CTR and position for the chosen property. Free.

     Google's `searchAnalytics.query` for the property this site chose, with Google's own fields only:
    dates (at most 16 months), up to four of `date`, `hour`, `query`, `page`, `country`, `device`,
    `searchAppearance`, filter groups, `type`, `aggregationType`, `dataState`, `rowLimit` (at most
    25,000) and `startRow`. `more` is true when the page is full: ask again with the next `startRow` —
    the plugin pages through every row of a large site. Needs `seo.read`.

    Args:
        body (SeoSearchAnalyticsQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: SeoSearchAnalyticsQuery,
) -> Error | None:
    """Search Console clicks, impressions, CTR and position for the chosen property. Free.

     Google's `searchAnalytics.query` for the property this site chose, with Google's own fields only:
    dates (at most 16 months), up to four of `date`, `hour`, `query`, `page`, `country`, `device`,
    `searchAppearance`, filter groups, `type`, `aggregationType`, `dataState`, `rowLimit` (at most
    25,000) and `startRow`. `more` is true when the page is full: ask again with the next `startRow` —
    the plugin pages through every row of a large site. Needs `seo.read`.

    Args:
        body (SeoSearchAnalyticsQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoSearchAnalyticsQuery,
) -> Response[Error]:
    """Search Console clicks, impressions, CTR and position for the chosen property. Free.

     Google's `searchAnalytics.query` for the property this site chose, with Google's own fields only:
    dates (at most 16 months), up to four of `date`, `hour`, `query`, `page`, `country`, `device`,
    `searchAppearance`, filter groups, `type`, `aggregationType`, `dataState`, `rowLimit` (at most
    25,000) and `startRow`. `more` is true when the page is full: ask again with the next `startRow` —
    the plugin pages through every row of a large site. Needs `seo.read`.

    Args:
        body (SeoSearchAnalyticsQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoSearchAnalyticsQuery,
) -> Error | None:
    """Search Console clicks, impressions, CTR and position for the chosen property. Free.

     Google's `searchAnalytics.query` for the property this site chose, with Google's own fields only:
    dates (at most 16 months), up to four of `date`, `hour`, `query`, `page`, `country`, `device`,
    `searchAppearance`, filter groups, `type`, `aggregationType`, `dataState`, `rowLimit` (at most
    25,000) and `startRow`. `more` is true when the page is full: ask again with the next `startRow` —
    the plugin pages through every row of a large site. Needs `seo.read`.

    Args:
        body (SeoSearchAnalyticsQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
