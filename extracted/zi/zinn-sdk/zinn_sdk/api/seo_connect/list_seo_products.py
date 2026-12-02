from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_product_catalogue import SeoProductCatalogue
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/products",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoProductCatalogue | None:
    if response.status_code == 200:
        response_200 = SeoProductCatalogue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoProductCatalogue]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoProductCatalogue]:
    """The site's credit tools and what one unit of each costs.

     Every tool a connected site can run from Zinn® credits — local rank grid, reviews, Google Shopping
    and Amazon shelves, YouTube rankings, competitor traffic, results-page snapshots, brand sentiment,
    technology lookup, "People also ask" questions and content briefs — with the unit each is billed in
    and that unit's price, read from the price rows (V1's own prices). Spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductCatalogue]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SeoProductCatalogue | None:
    """The site's credit tools and what one unit of each costs.

     Every tool a connected site can run from Zinn® credits — local rank grid, reviews, Google Shopping
    and Amazon shelves, YouTube rankings, competitor traffic, results-page snapshots, brand sentiment,
    technology lookup, "People also ask" questions and content briefs — with the unit each is billed in
    and that unit's price, read from the price rows (V1's own prices). Spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductCatalogue
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoProductCatalogue]:
    """The site's credit tools and what one unit of each costs.

     Every tool a connected site can run from Zinn® credits — local rank grid, reviews, Google Shopping
    and Amazon shelves, YouTube rankings, competitor traffic, results-page snapshots, brand sentiment,
    technology lookup, "People also ask" questions and content briefs — with the unit each is billed in
    and that unit's price, read from the price rows (V1's own prices). Spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoProductCatalogue]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SeoProductCatalogue | None:
    """The site's credit tools and what one unit of each costs.

     Every tool a connected site can run from Zinn® credits — local rank grid, reviews, Google Shopping
    and Amazon shelves, YouTube rankings, competitor traffic, results-page snapshots, brand sentiment,
    technology lookup, "People also ask" questions and content briefs — with the unit each is billed in
    and that unit's price, read from the price rows (V1's own prices). Spends nothing.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoProductCatalogue
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
