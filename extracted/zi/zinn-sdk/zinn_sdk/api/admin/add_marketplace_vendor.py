from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_vendor import MarketplaceVendor
from ...models.marketplace_vendor_create import MarketplaceVendorCreate
from ...types import Response


def _get_kwargs(
    *,
    body: MarketplaceVendorCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/vendors",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVendor | None:
    if response.status_code == 201:
        response_201 = MarketplaceVendor.from_dict(response.json())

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
) -> Response[Error | MarketplaceVendor]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorCreate,
) -> Response[Error | MarketplaceVendor]:
    """Register an existing organization as a vendor (staff).

     The **staff** path onto the vendor table, so a per-vendor commission override has something to point
    at. The self-service "Become a vendor" journey — from inside the dashboard and standalone from the
    public site (docs/78 §3.1) — is M1 and lands on the customer surface.

    Both paths create the same row against the same org, which is why `org_id` is unique: whichever runs
    second finds the row rather than making a duplicate.

    Args:
        body (MarketplaceVendorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendor]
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
    body: MarketplaceVendorCreate,
) -> Error | MarketplaceVendor | None:
    """Register an existing organization as a vendor (staff).

     The **staff** path onto the vendor table, so a per-vendor commission override has something to point
    at. The self-service "Become a vendor" journey — from inside the dashboard and standalone from the
    public site (docs/78 §3.1) — is M1 and lands on the customer surface.

    Both paths create the same row against the same org, which is why `org_id` is unique: whichever runs
    second finds the row rather than making a duplicate.

    Args:
        body (MarketplaceVendorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendor
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorCreate,
) -> Response[Error | MarketplaceVendor]:
    """Register an existing organization as a vendor (staff).

     The **staff** path onto the vendor table, so a per-vendor commission override has something to point
    at. The self-service "Become a vendor" journey — from inside the dashboard and standalone from the
    public site (docs/78 §3.1) — is M1 and lands on the customer surface.

    Both paths create the same row against the same org, which is why `org_id` is unique: whichever runs
    second finds the row rather than making a duplicate.

    Args:
        body (MarketplaceVendorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendor]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceVendorCreate,
) -> Error | MarketplaceVendor | None:
    """Register an existing organization as a vendor (staff).

     The **staff** path onto the vendor table, so a per-vendor commission override has something to point
    at. The self-service "Become a vendor" journey — from inside the dashboard and standalone from the
    public site (docs/78 §3.1) — is M1 and lands on the customer surface.

    Both paths create the same row against the same org, which is why `org_id` is unique: whichever runs
    second finds the row rather than making a duplicate.

    Args:
        body (MarketplaceVendorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendor
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
