from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_listing_from_site_body import ListListingFromSiteBody
from ...models.marketplace_listing import MarketplaceListing
from ...types import Response


def _get_kwargs(
    *,
    body: ListListingFromSiteBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/from-site",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListing | None:
    if response.status_code == 201:
        response_201 = MarketplaceListing.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceListing]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ListListingFromSiteBody,
) -> Response[Error | MarketplaceListing]:
    """Sell a site hosted with Zinn® — a draft listing, filled in from the site.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `website` listing pointed at the site, with the domain filled in, our own server-log traffic and
    uptime measured onto it, and the platform's checklist rows added. When it sells, the site, its
    files, database, DNS, mail, remaining paid term and registered domain move into the buyer's account
    automatically.

    Needs `sites.transfer` on the site's organization AND an approved Zinner® account. Refused at
    listing time for anything that would make the sale undeliverable — a site that is not active or has
    no paid term of its own.

    Args:
        body (ListListingFromSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListing]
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
    client: AuthenticatedClient | Client,
    body: ListListingFromSiteBody,
) -> Error | MarketplaceListing | None:
    """Sell a site hosted with Zinn® — a draft listing, filled in from the site.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `website` listing pointed at the site, with the domain filled in, our own server-log traffic and
    uptime measured onto it, and the platform's checklist rows added. When it sells, the site, its
    files, database, DNS, mail, remaining paid term and registered domain move into the buyer's account
    automatically.

    Needs `sites.transfer` on the site's organization AND an approved Zinner® account. Refused at
    listing time for anything that would make the sale undeliverable — a site that is not active or has
    no paid term of its own.

    Args:
        body (ListListingFromSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListing
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ListListingFromSiteBody,
) -> Response[Error | MarketplaceListing]:
    """Sell a site hosted with Zinn® — a draft listing, filled in from the site.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `website` listing pointed at the site, with the domain filled in, our own server-log traffic and
    uptime measured onto it, and the platform's checklist rows added. When it sells, the site, its
    files, database, DNS, mail, remaining paid term and registered domain move into the buyer's account
    automatically.

    Needs `sites.transfer` on the site's organization AND an approved Zinner® account. Refused at
    listing time for anything that would make the sale undeliverable — a site that is not active or has
    no paid term of its own.

    Args:
        body (ListListingFromSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListing]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ListListingFromSiteBody,
) -> Error | MarketplaceListing | None:
    """Sell a site hosted with Zinn® — a draft listing, filled in from the site.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `website` listing pointed at the site, with the domain filled in, our own server-log traffic and
    uptime measured onto it, and the platform's checklist rows added. When it sells, the site, its
    files, database, DNS, mail, remaining paid term and registered domain move into the buyer's account
    automatically.

    Needs `sites.transfer` on the site's organization AND an approved Zinner® account. Refused at
    listing time for anything that would make the sale undeliverable — a site that is not active or has
    no paid term of its own.

    Args:
        body (ListListingFromSiteBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListing
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
