from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_order_workspace import MarketplaceOrderWorkspace
from ...models.marketplace_requirements_submission import MarketplaceRequirementsSubmission
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
    *,
    body: MarketplaceRequirementsSubmission,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/orders/{sale_id}/requirements".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceOrderWorkspace | None:
    if response.status_code == 200:
        response_200 = MarketplaceOrderWorkspace.from_dict(response.json())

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
) -> Response[Error | MarketplaceOrderWorkspace]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRequirementsSubmission,
) -> Response[Error | MarketplaceOrderWorkspace]:
    """The buyer's brief — and the thing that starts the delivery clock.

     Requires `billing.payment.manage` in the buyer's organisation. A paid order used to arrive carrying
    a package name and nothing else: the seller could not start, the clock was running, and there was no
    channel to ask.

    **Submitting is what starts the delivery clock.** Until this call the seller's deadline does not
    exist, so the days a buyer spends writing their brief are never billed against the seller's deadline
    and a seller is never late for work they could not begin.

    The questions come from the order's own frozen `requirements_schema` — a snapshot taken at purchase,
    so a seller who rewrites their questions tomorrow cannot change what this buyer was asked.

    Buyer only. A seller gets a 404, the same way acceptance is the buyer's act alone.

    Args:
        sale_id (UUID):
        body (MarketplaceRequirementsSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderWorkspace]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRequirementsSubmission,
) -> Error | MarketplaceOrderWorkspace | None:
    """The buyer's brief — and the thing that starts the delivery clock.

     Requires `billing.payment.manage` in the buyer's organisation. A paid order used to arrive carrying
    a package name and nothing else: the seller could not start, the clock was running, and there was no
    channel to ask.

    **Submitting is what starts the delivery clock.** Until this call the seller's deadline does not
    exist, so the days a buyer spends writing their brief are never billed against the seller's deadline
    and a seller is never late for work they could not begin.

    The questions come from the order's own frozen `requirements_schema` — a snapshot taken at purchase,
    so a seller who rewrites their questions tomorrow cannot change what this buyer was asked.

    Buyer only. A seller gets a 404, the same way acceptance is the buyer's act alone.

    Args:
        sale_id (UUID):
        body (MarketplaceRequirementsSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceOrderWorkspace
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRequirementsSubmission,
) -> Response[Error | MarketplaceOrderWorkspace]:
    """The buyer's brief — and the thing that starts the delivery clock.

     Requires `billing.payment.manage` in the buyer's organisation. A paid order used to arrive carrying
    a package name and nothing else: the seller could not start, the clock was running, and there was no
    channel to ask.

    **Submitting is what starts the delivery clock.** Until this call the seller's deadline does not
    exist, so the days a buyer spends writing their brief are never billed against the seller's deadline
    and a seller is never late for work they could not begin.

    The questions come from the order's own frozen `requirements_schema` — a snapshot taken at purchase,
    so a seller who rewrites their questions tomorrow cannot change what this buyer was asked.

    Buyer only. A seller gets a 404, the same way acceptance is the buyer's act alone.

    Args:
        sale_id (UUID):
        body (MarketplaceRequirementsSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderWorkspace]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceRequirementsSubmission,
) -> Error | MarketplaceOrderWorkspace | None:
    """The buyer's brief — and the thing that starts the delivery clock.

     Requires `billing.payment.manage` in the buyer's organisation. A paid order used to arrive carrying
    a package name and nothing else: the seller could not start, the clock was running, and there was no
    channel to ask.

    **Submitting is what starts the delivery clock.** Until this call the seller's deadline does not
    exist, so the days a buyer spends writing their brief are never billed against the seller's deadline
    and a seller is never late for work they could not begin.

    The questions come from the order's own frozen `requirements_schema` — a snapshot taken at purchase,
    so a seller who rewrites their questions tomorrow cannot change what this buyer was asked.

    Buyer only. A seller gets a 404, the same way acceptance is the buyer's act alone.

    Args:
        sale_id (UUID):
        body (MarketplaceRequirementsSubmission):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceOrderWorkspace
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
