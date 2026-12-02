from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_seo_data_feed_source import RunSeoDataFeedSource
from ...models.seo_data_feed import SeoDataFeed
from ...types import Response


def _get_kwargs(
    source: RunSeoDataFeedSource,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/data-sources/{source}/run".format(
            source=quote(str(source), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoDataFeed | None:
    if response.status_code == 202:
        response_202 = SeoDataFeed.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoDataFeed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    source: RunSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoDataFeed]:
    """Check this source for the site now.

     Starts one check (a Temporal workflow) and answers `202` at once; read the result with
    `getSeoDataSources`. Spends the site owner's own units at the vendor — or, for Zinn® Authority,
    Zinn® credit (paid up front, refunded for domains with no answer; needs `seo.spend`). Needs
    `seo.run`.

    Args:
        source (RunSeoDataFeedSource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataFeed]
    """

    kwargs = _get_kwargs(
        source=source,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    source: RunSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
) -> Error | SeoDataFeed | None:
    """Check this source for the site now.

     Starts one check (a Temporal workflow) and answers `202` at once; read the result with
    `getSeoDataSources`. Spends the site owner's own units at the vendor — or, for Zinn® Authority,
    Zinn® credit (paid up front, refunded for domains with no answer; needs `seo.spend`). Needs
    `seo.run`.

    Args:
        source (RunSeoDataFeedSource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDataFeed
    """

    return sync_detailed(
        source=source,
        client=client,
    ).parsed


async def asyncio_detailed(
    source: RunSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoDataFeed]:
    """Check this source for the site now.

     Starts one check (a Temporal workflow) and answers `202` at once; read the result with
    `getSeoDataSources`. Spends the site owner's own units at the vendor — or, for Zinn® Authority,
    Zinn® credit (paid up front, refunded for domains with no answer; needs `seo.spend`). Needs
    `seo.run`.

    Args:
        source (RunSeoDataFeedSource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataFeed]
    """

    kwargs = _get_kwargs(
        source=source,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    source: RunSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
) -> Error | SeoDataFeed | None:
    """Check this source for the site now.

     Starts one check (a Temporal workflow) and answers `202` at once; read the result with
    `getSeoDataSources`. Spends the site owner's own units at the vendor — or, for Zinn® Authority,
    Zinn® credit (paid up front, refunded for domains with no answer; needs `seo.spend`). Needs
    `seo.run`.

    Args:
        source (RunSeoDataFeedSource):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDataFeed
    """

    return (
        await asyncio_detailed(
            source=source,
            client=client,
        )
    ).parsed
