import datetime
from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.commission_resolution import CommissionResolution
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    vendor_id: UUID | Unset = UNSET,
    listing_type_id: UUID | Unset = UNSET,
    at: datetime.date | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_vendor_id: str | Unset = UNSET
    if not isinstance(vendor_id, Unset):
        json_vendor_id = str(vendor_id)
    params["vendor_id"] = json_vendor_id

    json_listing_type_id: str | Unset = UNSET
    if not isinstance(listing_type_id, Unset):
        json_listing_type_id = str(listing_type_id)
    params["listing_type_id"] = json_listing_type_id

    json_at: str | Unset = UNSET
    if not isinstance(at, Unset):
        json_at = at.isoformat()
    params["at"] = json_at

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/commission-rates/resolve",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CommissionResolution | Error | None:
    if response.status_code == 200:
        response_200 = CommissionResolution.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CommissionResolution | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    vendor_id: UUID | Unset = UNSET,
    listing_type_id: UUID | Unset = UNSET,
    at: datetime.date | Unset = UNSET,
) -> Response[CommissionResolution | Error]:
    """What commission applies to this vendor and type on this date (staff).

     docs/78 §10.2 — most specific wins: `vendor + listing_type` → `vendor` → `listing_type` → the
    platform default.

    ⭐⭐ **The answer names the row that produced it.** §10.3 freezes the rate *and* its row id onto every
    order, so a historical payout can always be explained by pointing at the row that priced it; a bare
    percentage would be an answer with no evidence and no way to tell an override from the default.
    `rate_id` is null only for the first-party vendor, where there is no row by design.

    ⛔ With no row in force this returns **422**, never a plausible default. A fallback percentage would
    be a rate nobody entered and nobody can date.

    Args:
        vendor_id (UUID | Unset):
        listing_type_id (UUID | Unset):
        at (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CommissionResolution | Error]
    """

    kwargs = _get_kwargs(
        vendor_id=vendor_id,
        listing_type_id=listing_type_id,
        at=at,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    vendor_id: UUID | Unset = UNSET,
    listing_type_id: UUID | Unset = UNSET,
    at: datetime.date | Unset = UNSET,
) -> CommissionResolution | Error | None:
    """What commission applies to this vendor and type on this date (staff).

     docs/78 §10.2 — most specific wins: `vendor + listing_type` → `vendor` → `listing_type` → the
    platform default.

    ⭐⭐ **The answer names the row that produced it.** §10.3 freezes the rate *and* its row id onto every
    order, so a historical payout can always be explained by pointing at the row that priced it; a bare
    percentage would be an answer with no evidence and no way to tell an override from the default.
    `rate_id` is null only for the first-party vendor, where there is no row by design.

    ⛔ With no row in force this returns **422**, never a plausible default. A fallback percentage would
    be a rate nobody entered and nobody can date.

    Args:
        vendor_id (UUID | Unset):
        listing_type_id (UUID | Unset):
        at (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CommissionResolution | Error
    """

    return sync_detailed(
        client=client,
        vendor_id=vendor_id,
        listing_type_id=listing_type_id,
        at=at,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    vendor_id: UUID | Unset = UNSET,
    listing_type_id: UUID | Unset = UNSET,
    at: datetime.date | Unset = UNSET,
) -> Response[CommissionResolution | Error]:
    """What commission applies to this vendor and type on this date (staff).

     docs/78 §10.2 — most specific wins: `vendor + listing_type` → `vendor` → `listing_type` → the
    platform default.

    ⭐⭐ **The answer names the row that produced it.** §10.3 freezes the rate *and* its row id onto every
    order, so a historical payout can always be explained by pointing at the row that priced it; a bare
    percentage would be an answer with no evidence and no way to tell an override from the default.
    `rate_id` is null only for the first-party vendor, where there is no row by design.

    ⛔ With no row in force this returns **422**, never a plausible default. A fallback percentage would
    be a rate nobody entered and nobody can date.

    Args:
        vendor_id (UUID | Unset):
        listing_type_id (UUID | Unset):
        at (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CommissionResolution | Error]
    """

    kwargs = _get_kwargs(
        vendor_id=vendor_id,
        listing_type_id=listing_type_id,
        at=at,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    vendor_id: UUID | Unset = UNSET,
    listing_type_id: UUID | Unset = UNSET,
    at: datetime.date | Unset = UNSET,
) -> CommissionResolution | Error | None:
    """What commission applies to this vendor and type on this date (staff).

     docs/78 §10.2 — most specific wins: `vendor + listing_type` → `vendor` → `listing_type` → the
    platform default.

    ⭐⭐ **The answer names the row that produced it.** §10.3 freezes the rate *and* its row id onto every
    order, so a historical payout can always be explained by pointing at the row that priced it; a bare
    percentage would be an answer with no evidence and no way to tell an override from the default.
    `rate_id` is null only for the first-party vendor, where there is no row by design.

    ⛔ With no row in force this returns **422**, never a plausible default. A fallback percentage would
    be a rate nobody entered and nobody can date.

    Args:
        vendor_id (UUID | Unset):
        listing_type_id (UUID | Unset):
        at (datetime.date | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CommissionResolution | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            vendor_id=vendor_id,
            listing_type_id=listing_type_id,
            at=at,
        )
    ).parsed
