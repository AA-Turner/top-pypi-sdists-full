from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_package_list import MarketplacePackageList
from ...models.marketplace_packages_update import MarketplacePackagesUpdate
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: MarketplacePackagesUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/marketplace/listings/{listing_id}/packages".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePackageList | None:
    if response.status_code == 200:
        response_200 = MarketplacePackageList.from_dict(response.json())

        return response_200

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
) -> Response[Error | MarketplacePackageList]:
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
    body: MarketplacePackagesUpdate,
) -> Response[Error | MarketplacePackageList]:
    """Replace the whole package list.

     Requires `marketplace.sell` in the seller's organisation. Whole-list, like the field schema and for
    the same reason: per-package create/delete reopens the read-then-write race defect recorded, and
    position ordering only means anything as a set.

    The cap is `Marketplace.max_packages` — a ROW an operator can change, not a database constraint that
    would need a migration.

    Args:
        listing_id (UUID):
        body (MarketplacePackagesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePackageList]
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
    body: MarketplacePackagesUpdate,
) -> Error | MarketplacePackageList | None:
    """Replace the whole package list.

     Requires `marketplace.sell` in the seller's organisation. Whole-list, like the field schema and for
    the same reason: per-package create/delete reopens the read-then-write race defect recorded, and
    position ordering only means anything as a set.

    The cap is `Marketplace.max_packages` — a ROW an operator can change, not a database constraint that
    would need a migration.

    Args:
        listing_id (UUID):
        body (MarketplacePackagesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePackageList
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
    body: MarketplacePackagesUpdate,
) -> Response[Error | MarketplacePackageList]:
    """Replace the whole package list.

     Requires `marketplace.sell` in the seller's organisation. Whole-list, like the field schema and for
    the same reason: per-package create/delete reopens the read-then-write race defect recorded, and
    position ordering only means anything as a set.

    The cap is `Marketplace.max_packages` — a ROW an operator can change, not a database constraint that
    would need a migration.

    Args:
        listing_id (UUID):
        body (MarketplacePackagesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePackageList]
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
    body: MarketplacePackagesUpdate,
) -> Error | MarketplacePackageList | None:
    """Replace the whole package list.

     Requires `marketplace.sell` in the seller's organisation. Whole-list, like the field schema and for
    the same reason: per-package create/delete reopens the read-then-write race defect recorded, and
    position ordering only means anything as a set.

    The cap is `Marketplace.max_packages` — a ROW an operator can change, not a database constraint that
    would need a migration.

    Args:
        listing_id (UUID):
        body (MarketplacePackagesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePackageList
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
