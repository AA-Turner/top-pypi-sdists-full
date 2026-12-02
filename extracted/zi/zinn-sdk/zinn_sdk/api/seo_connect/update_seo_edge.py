from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_edge_update_input import SeoEdgeUpdateInput
from ...models.seo_edge_update_result import SeoEdgeUpdateResult
from ...types import Response


def _get_kwargs(
    *,
    body: SeoEdgeUpdateInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connection/edge",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoEdgeUpdateResult | None:
    if response.status_code == 200:
        response_200 = SeoEdgeUpdateResult.from_dict(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoEdgeUpdateResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoEdgeUpdateInput,
) -> Response[Error | SeoEdgeUpdateResult]:
    """Purge the site's pages at the edge and set its AI-crawler rule. Free.

     Called by the plugin when an SEO change makes pages stale (`purge_urls`, up to 30, on this site
    only) or changes many at once (`purge_everything`: server and edge cache, like the dashboard's Clear
    cache), and when its AI-crawler setting changes (`ai_bots`: `block` blocks AI crawlers at the edge,
    `allow` lets them through). The crawler rule is zone-wide, so it is refused on a zone shared by
    several sites (`422`), on a site our team holds back from automatic edge changes (`409`) and where
    we hold no credential for the CDN (`409`). A site not on Zinn® hosting is `409`. Audited. Needs
    `seo.run`.

    Args:
        body (SeoEdgeUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoEdgeUpdateResult]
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
    body: SeoEdgeUpdateInput,
) -> Error | SeoEdgeUpdateResult | None:
    """Purge the site's pages at the edge and set its AI-crawler rule. Free.

     Called by the plugin when an SEO change makes pages stale (`purge_urls`, up to 30, on this site
    only) or changes many at once (`purge_everything`: server and edge cache, like the dashboard's Clear
    cache), and when its AI-crawler setting changes (`ai_bots`: `block` blocks AI crawlers at the edge,
    `allow` lets them through). The crawler rule is zone-wide, so it is refused on a zone shared by
    several sites (`422`), on a site our team holds back from automatic edge changes (`409`) and where
    we hold no credential for the CDN (`409`). A site not on Zinn® hosting is `409`. Audited. Needs
    `seo.run`.

    Args:
        body (SeoEdgeUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoEdgeUpdateResult
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SeoEdgeUpdateInput,
) -> Response[Error | SeoEdgeUpdateResult]:
    """Purge the site's pages at the edge and set its AI-crawler rule. Free.

     Called by the plugin when an SEO change makes pages stale (`purge_urls`, up to 30, on this site
    only) or changes many at once (`purge_everything`: server and edge cache, like the dashboard's Clear
    cache), and when its AI-crawler setting changes (`ai_bots`: `block` blocks AI crawlers at the edge,
    `allow` lets them through). The crawler rule is zone-wide, so it is refused on a zone shared by
    several sites (`422`), on a site our team holds back from automatic edge changes (`409`) and where
    we hold no credential for the CDN (`409`). A site not on Zinn® hosting is `409`. Audited. Needs
    `seo.run`.

    Args:
        body (SeoEdgeUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoEdgeUpdateResult]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SeoEdgeUpdateInput,
) -> Error | SeoEdgeUpdateResult | None:
    """Purge the site's pages at the edge and set its AI-crawler rule. Free.

     Called by the plugin when an SEO change makes pages stale (`purge_urls`, up to 30, on this site
    only) or changes many at once (`purge_everything`: server and edge cache, like the dashboard's Clear
    cache), and when its AI-crawler setting changes (`ai_bots`: `block` blocks AI crawlers at the edge,
    `allow` lets them through). The crawler rule is zone-wide, so it is refused on a zone shared by
    several sites (`422`), on a site our team holds back from automatic edge changes (`409`) and where
    we hold no credential for the CDN (`409`). A site not on Zinn® hosting is `409`. Audited. Needs
    `seo.run`.

    Args:
        body (SeoEdgeUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoEdgeUpdateResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
