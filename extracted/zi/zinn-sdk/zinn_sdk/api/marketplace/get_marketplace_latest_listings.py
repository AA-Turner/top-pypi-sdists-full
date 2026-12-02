from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_latest_feed import MarketplaceLatestFeed
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 8,
    facet: list[str] | Unset = UNSET,
    category: list[str] | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["vertical"] = vertical

    params["limit"] = limit

    json_facet: list[str] | Unset = UNSET
    if not isinstance(facet, Unset):
        json_facet = facet

    params["facet"] = json_facet

    json_category: list[str] | Unset = UNSET
    if not isinstance(category, Unset):
        json_category = category

    params["category"] = json_category

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/latest",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceLatestFeed | None:
    if response.status_code == 200:
        response_200 = MarketplaceLatestFeed.from_dict(response.json())

        return response_200

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceLatestFeed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 8,
    facet: list[str] | Unset = UNSET,
    category: list[str] | Unset = UNSET,
) -> Response[Error | MarketplaceLatestFeed]:
    """The newest live listings, for a site that is not the storefront.

     docs/760 §2. A public, read-only feed of the newest live listings, built from the same card as the
    hub (`MarketplaceHubCard`): the domain is only ever the masked form, the price is the listing's
    public price, and no seller detail beyond the public display name is present. Anonymous, single
    variant, no cookie. Held for 60 seconds on the server and advertised with `Cache-Control: public,
    max-age=60`, because it is read by a browser island on every page view of `zinnguestposts.com` — a
    new listing appears within a minute, with no deploy.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 8.
        facet (list[str] | Unset):
        category (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceLatestFeed]
    """

    kwargs = _get_kwargs(
        locale=locale,
        vertical=vertical,
        limit=limit,
        facet=facet,
        category=category,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 8,
    facet: list[str] | Unset = UNSET,
    category: list[str] | Unset = UNSET,
) -> Error | MarketplaceLatestFeed | None:
    """The newest live listings, for a site that is not the storefront.

     docs/760 §2. A public, read-only feed of the newest live listings, built from the same card as the
    hub (`MarketplaceHubCard`): the domain is only ever the masked form, the price is the listing's
    public price, and no seller detail beyond the public display name is present. Anonymous, single
    variant, no cookie. Held for 60 seconds on the server and advertised with `Cache-Control: public,
    max-age=60`, because it is read by a browser island on every page view of `zinnguestposts.com` — a
    new listing appears within a minute, with no deploy.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 8.
        facet (list[str] | Unset):
        category (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceLatestFeed
    """

    return sync_detailed(
        client=client,
        locale=locale,
        vertical=vertical,
        limit=limit,
        facet=facet,
        category=category,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 8,
    facet: list[str] | Unset = UNSET,
    category: list[str] | Unset = UNSET,
) -> Response[Error | MarketplaceLatestFeed]:
    """The newest live listings, for a site that is not the storefront.

     docs/760 §2. A public, read-only feed of the newest live listings, built from the same card as the
    hub (`MarketplaceHubCard`): the domain is only ever the masked form, the price is the listing's
    public price, and no seller detail beyond the public display name is present. Anonymous, single
    variant, no cookie. Held for 60 seconds on the server and advertised with `Cache-Control: public,
    max-age=60`, because it is read by a browser island on every page view of `zinnguestposts.com` — a
    new listing appears within a minute, with no deploy.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 8.
        facet (list[str] | Unset):
        category (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceLatestFeed]
    """

    kwargs = _get_kwargs(
        locale=locale,
        vertical=vertical,
        limit=limit,
        facet=facet,
        category=category,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 8,
    facet: list[str] | Unset = UNSET,
    category: list[str] | Unset = UNSET,
) -> Error | MarketplaceLatestFeed | None:
    """The newest live listings, for a site that is not the storefront.

     docs/760 §2. A public, read-only feed of the newest live listings, built from the same card as the
    hub (`MarketplaceHubCard`): the domain is only ever the masked form, the price is the listing's
    public price, and no seller detail beyond the public display name is present. Anonymous, single
    variant, no cookie. Held for 60 seconds on the server and advertised with `Cache-Control: public,
    max-age=60`, because it is read by a browser island on every page view of `zinnguestposts.com` — a
    new listing appears within a minute, with no deploy.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 8.
        facet (list[str] | Unset):
        category (list[str] | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceLatestFeed
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            vertical=vertical,
            limit=limit,
            facet=facet,
            category=category,
        )
    ).parsed
