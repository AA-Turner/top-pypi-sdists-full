from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_listing_from_domain_body import ListListingFromDomainBody
from ...models.marketplace_listing import MarketplaceListing
from ...types import Response


def _get_kwargs(
    *,
    body: ListListingFromDomainBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/from-domain",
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
    body: ListListingFromDomainBody,
) -> Response[Error | MarketplaceListing]:
    """Sell a domain held with Zinn® — a draft listing, filled in from the domain.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `domain` listing. When it sells, the domain, its DNS zone and any mail on it move into the buyer's
    account with no transfer code; the seller's registrant record is NOT carried, and the buyer cannot
    confirm receipt until they have entered their own. While the listing is in review, live or paused
    the domain's transfer code, transfer lock, auto-renew and removal are held.

    Needs `domains.dns.manage` AND an approved Zinner® account. Refused for a domain that is not active,
    is the address of a site (sell the site), or expires within 30 days without auto-renew.

    Args:
        body (ListListingFromDomainBody):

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
    body: ListListingFromDomainBody,
) -> Error | MarketplaceListing | None:
    """Sell a domain held with Zinn® — a draft listing, filled in from the domain.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `domain` listing. When it sells, the domain, its DNS zone and any mail on it move into the buyer's
    account with no transfer code; the seller's registrant record is NOT carried, and the buyer cannot
    confirm receipt until they have entered their own. While the listing is in review, live or paused
    the domain's transfer code, transfer lock, auto-renew and removal are held.

    Needs `domains.dns.manage` AND an approved Zinner® account. Refused for a domain that is not active,
    is the address of a site (sell the site), or expires within 30 days without auto-renew.

    Args:
        body (ListListingFromDomainBody):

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
    body: ListListingFromDomainBody,
) -> Response[Error | MarketplaceListing]:
    """Sell a domain held with Zinn® — a draft listing, filled in from the domain.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `domain` listing. When it sells, the domain, its DNS zone and any mail on it move into the buyer's
    account with no transfer code; the seller's registrant record is NOT carried, and the buyer cannot
    confirm receipt until they have entered their own. While the listing is in review, live or paused
    the domain's transfer code, transfer lock, auto-renew and removal are held.

    Needs `domains.dns.manage` AND an approved Zinner® account. Refused for a domain that is not active,
    is the address of a site (sell the site), or expires within 30 days without auto-renew.

    Args:
        body (ListListingFromDomainBody):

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
    body: ListListingFromDomainBody,
) -> Error | MarketplaceListing | None:
    """Sell a domain held with Zinn® — a draft listing, filled in from the domain.

     Requires `marketplace.sell` in the seller's organisation. Creates (or returns the open) draft
    `domain` listing. When it sells, the domain, its DNS zone and any mail on it move into the buyer's
    account with no transfer code; the seller's registrant record is NOT carried, and the buyer cannot
    confirm receipt until they have entered their own. While the listing is in review, live or paused
    the domain's transfer code, transfer lock, auto-renew and removal are held.

    Needs `domains.dns.manage` AND an approved Zinner® account. Refused for a domain that is not active,
    is the address of a site (sell the site), or expires within 30 days without auto-renew.

    Args:
        body (ListListingFromDomainBody):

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
