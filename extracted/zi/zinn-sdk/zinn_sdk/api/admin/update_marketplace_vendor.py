from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_vendor import MarketplaceVendor
from ...models.marketplace_vendor_update import MarketplaceVendorUpdate
from ...types import Response


def _get_kwargs(
    vendor_id: UUID,
    *,
    body: MarketplaceVendorUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/vendors/{vendor_id}".format(
            vendor_id=quote(str(vendor_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVendor | None:
    if response.status_code == 200:
        response_200 = MarketplaceVendor.from_dict(response.json())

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
) -> Response[Error | MarketplaceVendor]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    vendor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorUpdate,
) -> Response[Error | MarketplaceVendor]:
    """Move a vendor through its states (staff).

     docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality. Suspending hides live listings
    while letting existing orders finish, and a closed vendor's outstanding balance still pays out.

    Args:
        vendor_id (UUID):
        body (MarketplaceVendorUpdate): Any subset. Omitted fields are left alone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendor]
    """

    kwargs = _get_kwargs(
        vendor_id=vendor_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    vendor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorUpdate,
) -> Error | MarketplaceVendor | None:
    """Move a vendor through its states (staff).

     docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality. Suspending hides live listings
    while letting existing orders finish, and a closed vendor's outstanding balance still pays out.

    Args:
        vendor_id (UUID):
        body (MarketplaceVendorUpdate): Any subset. Omitted fields are left alone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendor
    """

    return sync_detailed(
        vendor_id=vendor_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    vendor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorUpdate,
) -> Response[Error | MarketplaceVendor]:
    """Move a vendor through its states (staff).

     docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality. Suspending hides live listings
    while letting existing orders finish, and a closed vendor's outstanding balance still pays out.

    Args:
        vendor_id (UUID):
        body (MarketplaceVendorUpdate): Any subset. Omitted fields are left alone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendor]
    """

    kwargs = _get_kwargs(
        vendor_id=vendor_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    vendor_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorUpdate,
) -> Error | MarketplaceVendor | None:
    """Move a vendor through its states (staff).

     docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality. Suspending hides live listings
    while letting existing orders finish, and a closed vendor's outstanding balance still pays out.

    Args:
        vendor_id (UUID):
        body (MarketplaceVendorUpdate): Any subset. Omitted fields are left alone.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendor
    """

    return (
        await asyncio_detailed(
            vendor_id=vendor_id,
            client=client,
            body=body,
        )
    ).parsed
