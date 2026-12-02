from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.save_seo_data_feed_source import SaveSeoDataFeedSource
from ...models.seo_data_feed import SeoDataFeed
from ...models.seo_data_feed_input import SeoDataFeedInput
from ...types import Response


def _get_kwargs(
    source: SaveSeoDataFeedSource,
    *,
    body: SeoDataFeedInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-connection/data-sources/{source}/feed".format(
            source=quote(str(source), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoDataFeed | None:
    if response.status_code == 200:
        response_200 = SeoDataFeed.from_dict(response.json())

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
    source: SaveSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: SeoDataFeedInput,
) -> Response[Error | SeoDataFeed]:
    """Choose which metrics this site shows and tracks from a source, the alerts and the cadence.

     `show` are dashboard cards; `track` are kept as history and judged by `alerts` (`drops` / `rises` by
    at least `by`, or goes `above` / `below` `by` — the crossing, not every check it stays there).
    `cadence_days` is 1, 7 or 30. `enabled: false` pauses scheduled checks (`paused_user`). A keyed
    source needs its key connected first (`422 refusal.seoData.keyRequired`). Zinn® Authority spends
    Zinn® credit on every check, so it also needs `seo.spend`. Needs `seo.run`.

    Args:
        source (SaveSeoDataFeedSource):
        body (SeoDataFeedInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataFeed]
    """

    kwargs = _get_kwargs(
        source=source,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    source: SaveSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: SeoDataFeedInput,
) -> Error | SeoDataFeed | None:
    """Choose which metrics this site shows and tracks from a source, the alerts and the cadence.

     `show` are dashboard cards; `track` are kept as history and judged by `alerts` (`drops` / `rises` by
    at least `by`, or goes `above` / `below` `by` — the crossing, not every check it stays there).
    `cadence_days` is 1, 7 or 30. `enabled: false` pauses scheduled checks (`paused_user`). A keyed
    source needs its key connected first (`422 refusal.seoData.keyRequired`). Zinn® Authority spends
    Zinn® credit on every check, so it also needs `seo.spend`. Needs `seo.run`.

    Args:
        source (SaveSeoDataFeedSource):
        body (SeoDataFeedInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoDataFeed
    """

    return sync_detailed(
        source=source,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    source: SaveSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: SeoDataFeedInput,
) -> Response[Error | SeoDataFeed]:
    """Choose which metrics this site shows and tracks from a source, the alerts and the cadence.

     `show` are dashboard cards; `track` are kept as history and judged by `alerts` (`drops` / `rises` by
    at least `by`, or goes `above` / `below` `by` — the crossing, not every check it stays there).
    `cadence_days` is 1, 7 or 30. `enabled: false` pauses scheduled checks (`paused_user`). A keyed
    source needs its key connected first (`422 refusal.seoData.keyRequired`). Zinn® Authority spends
    Zinn® credit on every check, so it also needs `seo.spend`. Needs `seo.run`.

    Args:
        source (SaveSeoDataFeedSource):
        body (SeoDataFeedInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoDataFeed]
    """

    kwargs = _get_kwargs(
        source=source,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    source: SaveSeoDataFeedSource,
    *,
    client: AuthenticatedClient,
    body: SeoDataFeedInput,
) -> Error | SeoDataFeed | None:
    """Choose which metrics this site shows and tracks from a source, the alerts and the cadence.

     `show` are dashboard cards; `track` are kept as history and judged by `alerts` (`drops` / `rises` by
    at least `by`, or goes `above` / `below` `by` — the crossing, not every check it stays there).
    `cadence_days` is 1, 7 or 30. `enabled: false` pauses scheduled checks (`paused_user`). A keyed
    source needs its key connected first (`422 refusal.seoData.keyRequired`). Zinn® Authority spends
    Zinn® credit on every check, so it also needs `seo.spend`. Needs `seo.run`.

    Args:
        source (SaveSeoDataFeedSource):
        body (SeoDataFeedInput):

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
            body=body,
        )
    ).parsed
