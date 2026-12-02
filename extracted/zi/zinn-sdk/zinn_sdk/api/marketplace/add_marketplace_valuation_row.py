from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_marketplace_valuation_row_body import AddMarketplaceValuationRowBody
from ...models.add_marketplace_valuation_row_response_201 import AddMarketplaceValuationRowResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AddMarketplaceValuationRowBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/valuation-rows",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AddMarketplaceValuationRowResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = AddMarketplaceValuationRowResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AddMarketplaceValuationRowResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddMarketplaceValuationRowBody,
) -> Response[AddMarketplaceValuationRowResponse201 | Error]:
    """Add a newer dated valuation band or adjustment (staff, audited).

     marketplace.manage. `kind: band` (asset_class, profit_from_usd_minor, three multiples in hundredths,
    low <= mid <= high) or `kind: adjustment` (factor, bucket, delta_bps from -9000 to 10000); both need
    `effective_from` and a `source`. A row supersedes the older row for the same key from its date; rows
    are never edited. Audited as `marketplace.valuation.band_added` / `adjustment_added`. A second row
    for the same key and date is refused (`duplicate`).

    Args:
        body (AddMarketplaceValuationRowBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddMarketplaceValuationRowResponse201 | Error]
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
    body: AddMarketplaceValuationRowBody,
) -> AddMarketplaceValuationRowResponse201 | Error | None:
    """Add a newer dated valuation band or adjustment (staff, audited).

     marketplace.manage. `kind: band` (asset_class, profit_from_usd_minor, three multiples in hundredths,
    low <= mid <= high) or `kind: adjustment` (factor, bucket, delta_bps from -9000 to 10000); both need
    `effective_from` and a `source`. A row supersedes the older row for the same key from its date; rows
    are never edited. Audited as `marketplace.valuation.band_added` / `adjustment_added`. A second row
    for the same key and date is refused (`duplicate`).

    Args:
        body (AddMarketplaceValuationRowBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddMarketplaceValuationRowResponse201 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AddMarketplaceValuationRowBody,
) -> Response[AddMarketplaceValuationRowResponse201 | Error]:
    """Add a newer dated valuation band or adjustment (staff, audited).

     marketplace.manage. `kind: band` (asset_class, profit_from_usd_minor, three multiples in hundredths,
    low <= mid <= high) or `kind: adjustment` (factor, bucket, delta_bps from -9000 to 10000); both need
    `effective_from` and a `source`. A row supersedes the older row for the same key from its date; rows
    are never edited. Audited as `marketplace.valuation.band_added` / `adjustment_added`. A second row
    for the same key and date is refused (`duplicate`).

    Args:
        body (AddMarketplaceValuationRowBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddMarketplaceValuationRowResponse201 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AddMarketplaceValuationRowBody,
) -> AddMarketplaceValuationRowResponse201 | Error | None:
    """Add a newer dated valuation band or adjustment (staff, audited).

     marketplace.manage. `kind: band` (asset_class, profit_from_usd_minor, three multiples in hundredths,
    low <= mid <= high) or `kind: adjustment` (factor, bucket, delta_bps from -9000 to 10000); both need
    `effective_from` and a `source`. A row supersedes the older row for the same key from its date; rows
    are never edited. Audited as `marketplace.valuation.band_added` / `adjustment_added`. A second row
    for the same key and date is refused (`duplicate`).

    Args:
        body (AddMarketplaceValuationRowBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddMarketplaceValuationRowResponse201 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
