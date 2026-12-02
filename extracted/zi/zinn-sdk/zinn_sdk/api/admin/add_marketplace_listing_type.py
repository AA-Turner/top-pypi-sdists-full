from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing_type import MarketplaceListingType
from ...models.marketplace_listing_type_create import MarketplaceListingTypeCreate
from ...types import Response


def _get_kwargs(
    *,
    body: MarketplaceListingTypeCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/listing-types",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListingType | None:
    if response.status_code == 201:
        response_201 = MarketplaceListingType.from_dict(response.json())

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
) -> Response[Error | MarketplaceListingType]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingTypeCreate,
) -> Response[Error | MarketplaceListingType]:
    """Add a listing type (staff).

     ⛔ `tax_service_type` is required and has no default. It decides **which VAT return the money lands
    on** (docs/78 §13.1) and it is a property of the type, never of an individual listing — a vendor
    must not be able to pick their own VAT treatment.

    `key` is permanent once created; see the PATCH below for why.

    Args:
        body (MarketplaceListingTypeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingType]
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
    body: MarketplaceListingTypeCreate,
) -> Error | MarketplaceListingType | None:
    """Add a listing type (staff).

     ⛔ `tax_service_type` is required and has no default. It decides **which VAT return the money lands
    on** (docs/78 §13.1) and it is a property of the type, never of an individual listing — a vendor
    must not be able to pick their own VAT treatment.

    `key` is permanent once created; see the PATCH below for why.

    Args:
        body (MarketplaceListingTypeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingType
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingTypeCreate,
) -> Response[Error | MarketplaceListingType]:
    """Add a listing type (staff).

     ⛔ `tax_service_type` is required and has no default. It decides **which VAT return the money lands
    on** (docs/78 §13.1) and it is a property of the type, never of an individual listing — a vendor
    must not be able to pick their own VAT treatment.

    `key` is permanent once created; see the PATCH below for why.

    Args:
        body (MarketplaceListingTypeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingType]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingTypeCreate,
) -> Error | MarketplaceListingType | None:
    """Add a listing type (staff).

     ⛔ `tax_service_type` is required and has no default. It decides **which VAT return the money lands
    on** (docs/78 §13.1) and it is a property of the type, never of an individual listing — a vendor
    must not be able to pick their own VAT treatment.

    `key` is permanent once created; see the PATCH below for why.

    Args:
        body (MarketplaceListingTypeCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingType
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
