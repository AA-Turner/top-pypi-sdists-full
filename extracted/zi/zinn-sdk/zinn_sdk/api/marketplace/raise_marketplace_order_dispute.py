from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_order_dispute import MarketplaceOrderDispute
from ...models.raise_marketplace_order_dispute_body import RaiseMarketplaceOrderDisputeBody
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
    *,
    body: RaiseMarketplaceOrderDisputeBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/orders/{sale_id}/dispute".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceOrderDispute | None:
    if response.status_code == 200:
        response_200 = MarketplaceOrderDispute.from_dict(response.json())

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
) -> Response[Error | MarketplaceOrderDispute]:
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
    body: RaiseMarketplaceOrderDisputeBody,
) -> Response[Error | MarketplaceOrderDispute]:
    """The buyer disputes an order — stops the acceptance clock and holds the payout.

     Requires `billing.payment.manage` in the buyer's organisation. Buyer only (a seller receives 404). A
    reason is required. The sale moves to `disputed`, the auto-accept deadline is cleared, no path can
    release the seller's payable until staff decide, and the seller, the buyer and marketplace staff are
    notified.

    Args:
        sale_id (UUID):
        body (RaiseMarketplaceOrderDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderDispute]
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
    body: RaiseMarketplaceOrderDisputeBody,
) -> Error | MarketplaceOrderDispute | None:
    """The buyer disputes an order — stops the acceptance clock and holds the payout.

     Requires `billing.payment.manage` in the buyer's organisation. Buyer only (a seller receives 404). A
    reason is required. The sale moves to `disputed`, the auto-accept deadline is cleared, no path can
    release the seller's payable until staff decide, and the seller, the buyer and marketplace staff are
    notified.

    Args:
        sale_id (UUID):
        body (RaiseMarketplaceOrderDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceOrderDispute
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
    body: RaiseMarketplaceOrderDisputeBody,
) -> Response[Error | MarketplaceOrderDispute]:
    """The buyer disputes an order — stops the acceptance clock and holds the payout.

     Requires `billing.payment.manage` in the buyer's organisation. Buyer only (a seller receives 404). A
    reason is required. The sale moves to `disputed`, the auto-accept deadline is cleared, no path can
    release the seller's payable until staff decide, and the seller, the buyer and marketplace staff are
    notified.

    Args:
        sale_id (UUID):
        body (RaiseMarketplaceOrderDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderDispute]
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
    body: RaiseMarketplaceOrderDisputeBody,
) -> Error | MarketplaceOrderDispute | None:
    """The buyer disputes an order — stops the acceptance clock and holds the payout.

     Requires `billing.payment.manage` in the buyer's organisation. Buyer only (a seller receives 404). A
    reason is required. The sale moves to `disputed`, the auto-accept deadline is cleared, no path can
    release the seller's payable until staff decide, and the seller, the buyer and marketplace staff are
    notified.

    Args:
        sale_id (UUID):
        body (RaiseMarketplaceOrderDisputeBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceOrderDispute
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
