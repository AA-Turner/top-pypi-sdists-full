from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_handover_action import MarketplaceHandoverAction
from ...models.marketplace_handover_result import MarketplaceHandoverResult
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
    item_id: UUID,
    *,
    body: MarketplaceHandoverAction,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/orders/{sale_id}/handover/{item_id}".format(
            sale_id=quote(str(sale_id), safe=""),
            item_id=quote(str(item_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceHandoverResult | None:
    if response.status_code == 200:
        response_200 = MarketplaceHandoverResult.from_dict(response.json())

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
) -> Response[Error | MarketplaceHandoverResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sale_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceHandoverAction,
) -> Response[Error | MarketplaceHandoverResult]:
    """Tick one handover item — from your side of the order.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. Each item
    carries **two** confirmations: the seller marks it transferred, and the buyer marks it received.
    Funds release only when every required item is buyer-confirmed — a seller-only tick is not delivery.

    Which action a caller may take is decided server-side by which side of the order they are on. A
    seller marking an item received on the buyer's behalf would be a seller releasing their own money.

    A buyer can flag a single item as missing or wrong **without rejecting the whole sale**; that flag
    is what opens a dispute, with the checklist and the order chat as evidence.

    `order_accepted` is true when this tick was the last required one and the money has been released.

    Args:
        sale_id (UUID):
        item_id (UUID):
        body (MarketplaceHandoverAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceHandoverResult]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        item_id=item_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceHandoverAction,
) -> Error | MarketplaceHandoverResult | None:
    """Tick one handover item — from your side of the order.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. Each item
    carries **two** confirmations: the seller marks it transferred, and the buyer marks it received.
    Funds release only when every required item is buyer-confirmed — a seller-only tick is not delivery.

    Which action a caller may take is decided server-side by which side of the order they are on. A
    seller marking an item received on the buyer's behalf would be a seller releasing their own money.

    A buyer can flag a single item as missing or wrong **without rejecting the whole sale**; that flag
    is what opens a dispute, with the checklist and the order chat as evidence.

    `order_accepted` is true when this tick was the last required one and the money has been released.

    Args:
        sale_id (UUID):
        item_id (UUID):
        body (MarketplaceHandoverAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceHandoverResult
    """

    return sync_detailed(
        sale_id=sale_id,
        item_id=item_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceHandoverAction,
) -> Response[Error | MarketplaceHandoverResult]:
    """Tick one handover item — from your side of the order.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. Each item
    carries **two** confirmations: the seller marks it transferred, and the buyer marks it received.
    Funds release only when every required item is buyer-confirmed — a seller-only tick is not delivery.

    Which action a caller may take is decided server-side by which side of the order they are on. A
    seller marking an item received on the buyer's behalf would be a seller releasing their own money.

    A buyer can flag a single item as missing or wrong **without rejecting the whole sale**; that flag
    is what opens a dispute, with the checklist and the order chat as evidence.

    `order_accepted` is true when this tick was the last required one and the money has been released.

    Args:
        sale_id (UUID):
        item_id (UUID):
        body (MarketplaceHandoverAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceHandoverResult]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        item_id=item_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    item_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceHandoverAction,
) -> Error | MarketplaceHandoverResult | None:
    """Tick one handover item — from your side of the order.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. Each item
    carries **two** confirmations: the seller marks it transferred, and the buyer marks it received.
    Funds release only when every required item is buyer-confirmed — a seller-only tick is not delivery.

    Which action a caller may take is decided server-side by which side of the order they are on. A
    seller marking an item received on the buyer's behalf would be a seller releasing their own money.

    A buyer can flag a single item as missing or wrong **without rejecting the whole sale**; that flag
    is what opens a dispute, with the checklist and the order chat as evidence.

    `order_accepted` is true when this tick was the last required one and the money has been released.

    Args:
        sale_id (UUID):
        item_id (UUID):
        body (MarketplaceHandoverAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceHandoverResult
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            item_id=item_id,
            client=client,
            body=body,
        )
    ).parsed
