from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_listing_amazon_report_response_200 import GetMarketplaceListingAmazonReportResponse200
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/amazon-report".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetMarketplaceListingAmazonReportResponse200 | None:
    if response.status_code == 200:
        response_200 = GetMarketplaceListingAmazonReportResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetMarketplaceListingAmazonReportResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetMarketplaceListingAmazonReportResponse200]:
    """Whether your Amazon FBA listing can take an Amazon report, and what is stamped now.

     s1014 L69 (docs/1068 §4, owner Q7). `available` is false while the feature switch is off or the
    listing is not an Amazon FBA business. `current` is the stamped figures (or null).
    `supported_languages` lists the Seller Central languages the reader understands.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceListingAmazonReportResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetMarketplaceListingAmazonReportResponse200 | None:
    """Whether your Amazon FBA listing can take an Amazon report, and what is stamped now.

     s1014 L69 (docs/1068 §4, owner Q7). `available` is false while the feature switch is off or the
    listing is not an Amazon FBA business. `current` is the stamped figures (or null).
    `supported_languages` lists the Seller Central languages the reader understands.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceListingAmazonReportResponse200
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetMarketplaceListingAmazonReportResponse200]:
    """Whether your Amazon FBA listing can take an Amazon report, and what is stamped now.

     s1014 L69 (docs/1068 §4, owner Q7). `available` is false while the feature switch is off or the
    listing is not an Amazon FBA business. `current` is the stamped figures (or null).
    `supported_languages` lists the Seller Central languages the reader understands.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceListingAmazonReportResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetMarketplaceListingAmazonReportResponse200 | None:
    """Whether your Amazon FBA listing can take an Amazon report, and what is stamped now.

     s1014 L69 (docs/1068 §4, owner Q7). `available` is false while the feature switch is off or the
    listing is not an Amazon FBA business. `current` is the stamped figures (or null).
    `supported_languages` lists the Seller Central languages the reader understands.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceListingAmazonReportResponse200
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
