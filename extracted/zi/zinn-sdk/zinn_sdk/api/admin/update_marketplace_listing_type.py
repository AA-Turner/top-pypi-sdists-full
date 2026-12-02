from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing_type import MarketplaceListingType
from ...models.marketplace_listing_type_update import MarketplaceListingTypeUpdate
from ...types import Response


def _get_kwargs(
    listing_type_id: UUID,
    *,
    body: MarketplaceListingTypeUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/listing-types/{listing_type_id}".format(
            listing_type_id=quote(str(listing_type_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListingType | None:
    if response.status_code == 200:
        response_200 = MarketplaceListingType.from_dict(response.json())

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
) -> Response[Error | MarketplaceListingType]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingTypeUpdate,
) -> Response[Error | MarketplaceListingType]:
    """Edit or archive a listing type (staff).

     ⛔ **`key` cannot change**, and the refusal is deliberate (docs/78 §4.2). Every listing's stored
    field values and every commission rate scoped to the type are keyed on it, so a rename orphans them
    silently. Add a new type and archive this one.

    Args:
        listing_type_id (UUID):
        body (MarketplaceListingTypeUpdate): Any subset except `key`, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingType]
    """

    kwargs = _get_kwargs(
        listing_type_id=listing_type_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingTypeUpdate,
) -> Error | MarketplaceListingType | None:
    """Edit or archive a listing type (staff).

     ⛔ **`key` cannot change**, and the refusal is deliberate (docs/78 §4.2). Every listing's stored
    field values and every commission rate scoped to the type are keyed on it, so a rename orphans them
    silently. Add a new type and archive this one.

    Args:
        listing_type_id (UUID):
        body (MarketplaceListingTypeUpdate): Any subset except `key`, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingType
    """

    return sync_detailed(
        listing_type_id=listing_type_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingTypeUpdate,
) -> Response[Error | MarketplaceListingType]:
    """Edit or archive a listing type (staff).

     ⛔ **`key` cannot change**, and the refusal is deliberate (docs/78 §4.2). Every listing's stored
    field values and every commission rate scoped to the type are keyed on it, so a rename orphans them
    silently. Add a new type and archive this one.

    Args:
        listing_type_id (UUID):
        body (MarketplaceListingTypeUpdate): Any subset except `key`, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingType]
    """

    kwargs = _get_kwargs(
        listing_type_id=listing_type_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_type_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingTypeUpdate,
) -> Error | MarketplaceListingType | None:
    """Edit or archive a listing type (staff).

     ⛔ **`key` cannot change**, and the refusal is deliberate (docs/78 §4.2). Every listing's stored
    field values and every commission rate scoped to the type are keyed on it, so a rename orphans them
    silently. Add a new type and archive this one.

    Args:
        listing_type_id (UUID):
        body (MarketplaceListingTypeUpdate): Any subset except `key`, which is permanent.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingType
    """

    return (
        await asyncio_detailed(
            listing_type_id=listing_type_id,
            client=client,
            body=body,
        )
    ).parsed
