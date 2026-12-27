from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.upload_marketplace_listing_amazon_report_body import UploadMarketplaceListingAmazonReportBody
from ...models.upload_marketplace_listing_amazon_report_response_200 import (
    UploadMarketplaceListingAmazonReportResponse200,
)
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: UploadMarketplaceListingAmazonReportBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/amazon-report".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UploadMarketplaceListingAmazonReportResponse200 | None:
    if response.status_code == 200:
        response_200 = UploadMarketplaceListingAmazonReportResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UploadMarketplaceListingAmazonReportResponse200]:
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
    body: UploadMarketplaceListingAmazonReportBody,
) -> Response[Error | UploadMarketplaceListingAmazonReportResponse200]:
    """Add Amazon sales to your FBA listing from a Seller Central Date Range report.

     Requires `marketplace.sell` in the seller's organisation.. Multipart field `file`: the Date Range
    (transaction) report CSV exactly as Seller Central downloads it, in English (US, UK, Canada,
    Australia), German, French, Spanish, Italian or Japanese. Amounts and dates are parsed by the
    report's own conventions and never translated. The engine sums net proceeds (excluding transfers to
    the bank) and product sales per month in integer minor units over the last up to 12 consecutive
    months, and stamps four measured values (`amazon_net_proceeds`, `amazon_net_proceeds_monthly_avg`,
    `amazon_product_sales`, `amazon_report_months`) with `by: amazon_report`, the report's currency and
    its SHA-256. ⛔ The file is never stored (it holds buyers' postcodes). Refusals name the problem:
    `unknownLayout`, `numberFormat`, `dateFormat`, `monthGap`, `tooFewMonths`, `futureDates`,
    `mixedCurrencies`, `currencyUnknown`, `noOrders`, `notAReport`, `emptyFile`, `fileTooLarge`,
    `notThisKind`. 409 `switchOff` while the feature switch is off.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingAmazonReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadMarketplaceListingAmazonReportResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadMarketplaceListingAmazonReportBody,
) -> Error | UploadMarketplaceListingAmazonReportResponse200 | None:
    """Add Amazon sales to your FBA listing from a Seller Central Date Range report.

     Requires `marketplace.sell` in the seller's organisation.. Multipart field `file`: the Date Range
    (transaction) report CSV exactly as Seller Central downloads it, in English (US, UK, Canada,
    Australia), German, French, Spanish, Italian or Japanese. Amounts and dates are parsed by the
    report's own conventions and never translated. The engine sums net proceeds (excluding transfers to
    the bank) and product sales per month in integer minor units over the last up to 12 consecutive
    months, and stamps four measured values (`amazon_net_proceeds`, `amazon_net_proceeds_monthly_avg`,
    `amazon_product_sales`, `amazon_report_months`) with `by: amazon_report`, the report's currency and
    its SHA-256. ⛔ The file is never stored (it holds buyers' postcodes). Refusals name the problem:
    `unknownLayout`, `numberFormat`, `dateFormat`, `monthGap`, `tooFewMonths`, `futureDates`,
    `mixedCurrencies`, `currencyUnknown`, `noOrders`, `notAReport`, `emptyFile`, `fileTooLarge`,
    `notThisKind`. 409 `switchOff` while the feature switch is off.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingAmazonReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadMarketplaceListingAmazonReportResponse200
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadMarketplaceListingAmazonReportBody,
) -> Response[Error | UploadMarketplaceListingAmazonReportResponse200]:
    """Add Amazon sales to your FBA listing from a Seller Central Date Range report.

     Requires `marketplace.sell` in the seller's organisation.. Multipart field `file`: the Date Range
    (transaction) report CSV exactly as Seller Central downloads it, in English (US, UK, Canada,
    Australia), German, French, Spanish, Italian or Japanese. Amounts and dates are parsed by the
    report's own conventions and never translated. The engine sums net proceeds (excluding transfers to
    the bank) and product sales per month in integer minor units over the last up to 12 consecutive
    months, and stamps four measured values (`amazon_net_proceeds`, `amazon_net_proceeds_monthly_avg`,
    `amazon_product_sales`, `amazon_report_months`) with `by: amazon_report`, the report's currency and
    its SHA-256. ⛔ The file is never stored (it holds buyers' postcodes). Refusals name the problem:
    `unknownLayout`, `numberFormat`, `dateFormat`, `monthGap`, `tooFewMonths`, `futureDates`,
    `mixedCurrencies`, `currencyUnknown`, `noOrders`, `notAReport`, `emptyFile`, `fileTooLarge`,
    `notThisKind`. 409 `switchOff` while the feature switch is off.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingAmazonReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadMarketplaceListingAmazonReportResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadMarketplaceListingAmazonReportBody,
) -> Error | UploadMarketplaceListingAmazonReportResponse200 | None:
    """Add Amazon sales to your FBA listing from a Seller Central Date Range report.

     Requires `marketplace.sell` in the seller's organisation.. Multipart field `file`: the Date Range
    (transaction) report CSV exactly as Seller Central downloads it, in English (US, UK, Canada,
    Australia), German, French, Spanish, Italian or Japanese. Amounts and dates are parsed by the
    report's own conventions and never translated. The engine sums net proceeds (excluding transfers to
    the bank) and product sales per month in integer minor units over the last up to 12 consecutive
    months, and stamps four measured values (`amazon_net_proceeds`, `amazon_net_proceeds_monthly_avg`,
    `amazon_product_sales`, `amazon_report_months`) with `by: amazon_report`, the report's currency and
    its SHA-256. ⛔ The file is never stored (it holds buyers' postcodes). Refusals name the problem:
    `unknownLayout`, `numberFormat`, `dateFormat`, `monthGap`, `tooFewMonths`, `futureDates`,
    `mixedCurrencies`, `currencyUnknown`, `noOrders`, `notAReport`, `emptyFile`, `fileTooLarge`,
    `notThisKind`. 409 `switchOff` while the feature switch is off.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingAmazonReportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadMarketplaceListingAmazonReportResponse200
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
