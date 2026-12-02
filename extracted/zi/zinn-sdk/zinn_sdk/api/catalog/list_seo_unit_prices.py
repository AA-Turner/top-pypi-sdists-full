from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_unit_price_list import SeoUnitPriceList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/seo-unit-prices",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | SeoUnitPriceList | None:
    if response.status_code == 200:
        response_200 = SeoUnitPriceList.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | SeoUnitPriceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | SeoUnitPriceList]:
    """What one unit of every SEO credit tool costs.

     The price of one unit of every Zinn® SEO credit tool (a rank check, an audit page, a map-grid point,
    a content brief and the rest), read from the same price rows the point of spend reads, plus the
    minimum a run is ever charged (USD 0.02, owner ruling A238: measured cost x 4, rounded up to USD
    0.001; the link check stays USD 0.028). The public price page, the cost guide and `llms-full.txt`
    are generated from this, never typed (P5-065, docs/26 §7.0). **Public** catalogue data: no auth, no
    tenant scope, no vendor cost. Money is integer micro-dollars (§2.8). Cacheable like
    `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SeoUnitPriceList]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | SeoUnitPriceList | None:
    """What one unit of every SEO credit tool costs.

     The price of one unit of every Zinn® SEO credit tool (a rank check, an audit page, a map-grid point,
    a content brief and the rest), read from the same price rows the point of spend reads, plus the
    minimum a run is ever charged (USD 0.02, owner ruling A238: measured cost x 4, rounded up to USD
    0.001; the link check stays USD 0.028). The public price page, the cost guide and `llms-full.txt`
    are generated from this, never typed (P5-065, docs/26 §7.0). **Public** catalogue data: no auth, no
    tenant scope, no vendor cost. Money is integer micro-dollars (§2.8). Cacheable like
    `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SeoUnitPriceList
    """

    return sync_detailed(
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | SeoUnitPriceList]:
    """What one unit of every SEO credit tool costs.

     The price of one unit of every Zinn® SEO credit tool (a rank check, an audit page, a map-grid point,
    a content brief and the rest), read from the same price rows the point of spend reads, plus the
    minimum a run is ever charged (USD 0.02, owner ruling A238: measured cost x 4, rounded up to USD
    0.001; the link check stays USD 0.028). The public price page, the cost guide and `llms-full.txt`
    are generated from this, never typed (P5-065, docs/26 §7.0). **Public** catalogue data: no auth, no
    tenant scope, no vendor cost. Money is integer micro-dollars (§2.8). Cacheable like
    `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SeoUnitPriceList]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | SeoUnitPriceList | None:
    """What one unit of every SEO credit tool costs.

     The price of one unit of every Zinn® SEO credit tool (a rank check, an audit page, a map-grid point,
    a content brief and the rest), read from the same price rows the point of spend reads, plus the
    minimum a run is ever charged (USD 0.02, owner ruling A238: measured cost x 4, rounded up to USD
    0.001; the link check stays USD 0.028). The public price page, the cost guide and `llms-full.txt`
    are generated from this, never typed (P5-065, docs/26 §7.0). **Public** catalogue data: no auth, no
    tenant scope, no vendor cost. Money is integer micro-dollars (§2.8). Cacheable like
    `listCatalogPlans`.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SeoUnitPriceList
    """

    return (
        await asyncio_detailed(
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
