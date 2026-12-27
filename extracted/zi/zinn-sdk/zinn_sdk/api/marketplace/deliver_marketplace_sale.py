from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deliver_marketplace_sale_body import DeliverMarketplaceSaleBody
from ...models.error import Error
from ...models.marketplace_vendor_sale import MarketplaceVendorSale
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sale_id: UUID,
    *,
    body: DeliverMarketplaceSaleBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/vendor/sales/{sale_id}/deliver".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceVendorSale | None:
    if response.status_code == 200:
        response_200 = MarketplaceVendorSale.from_dict(response.json())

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
) -> Response[Error | MarketplaceVendorSale]:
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
    body: DeliverMarketplaceSaleBody | Unset = UNSET,
) -> Response[Error | MarketplaceVendorSale]:
    """Mark the work delivered — starts the buyer's acceptance window.

     Requires `marketplace.sell` in the seller's organisation. Delivery is the **seller's claim**, never
    the end of the sale, and it moves no money: it starts the buyer's acceptance window and nothing
    else.

    Redelivery after a revision **restarts** the clock, measured from the redelivery rather than from
    the original — the buyer's window is a window on the delivery in front of them. Without that, a
    seller redelivering on day four of a five-day window would hand the buyer one day to check a whole
    revision.

    Scoped to the SELLER's org. A buyer marking their own purchase delivered would be starting the clock
    that releases the seller's money before anything was sent.

    Args:
        sale_id (UUID):
        body (DeliverMarketplaceSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorSale]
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
    body: DeliverMarketplaceSaleBody | Unset = UNSET,
) -> Error | MarketplaceVendorSale | None:
    """Mark the work delivered — starts the buyer's acceptance window.

     Requires `marketplace.sell` in the seller's organisation. Delivery is the **seller's claim**, never
    the end of the sale, and it moves no money: it starts the buyer's acceptance window and nothing
    else.

    Redelivery after a revision **restarts** the clock, measured from the redelivery rather than from
    the original — the buyer's window is a window on the delivery in front of them. Without that, a
    seller redelivering on day four of a five-day window would hand the buyer one day to check a whole
    revision.

    Scoped to the SELLER's org. A buyer marking their own purchase delivered would be starting the clock
    that releases the seller's money before anything was sent.

    Args:
        sale_id (UUID):
        body (DeliverMarketplaceSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorSale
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
    body: DeliverMarketplaceSaleBody | Unset = UNSET,
) -> Response[Error | MarketplaceVendorSale]:
    """Mark the work delivered — starts the buyer's acceptance window.

     Requires `marketplace.sell` in the seller's organisation. Delivery is the **seller's claim**, never
    the end of the sale, and it moves no money: it starts the buyer's acceptance window and nothing
    else.

    Redelivery after a revision **restarts** the clock, measured from the redelivery rather than from
    the original — the buyer's window is a window on the delivery in front of them. Without that, a
    seller redelivering on day four of a five-day window would hand the buyer one day to check a whole
    revision.

    Scoped to the SELLER's org. A buyer marking their own purchase delivered would be starting the clock
    that releases the seller's money before anything was sent.

    Args:
        sale_id (UUID):
        body (DeliverMarketplaceSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceVendorSale]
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
    body: DeliverMarketplaceSaleBody | Unset = UNSET,
) -> Error | MarketplaceVendorSale | None:
    """Mark the work delivered — starts the buyer's acceptance window.

     Requires `marketplace.sell` in the seller's organisation. Delivery is the **seller's claim**, never
    the end of the sale, and it moves no money: it starts the buyer's acceptance window and nothing
    else.

    Redelivery after a revision **restarts** the clock, measured from the redelivery rather than from
    the original — the buyer's window is a window on the delivery in front of them. Without that, a
    seller redelivering on day four of a five-day window would hand the buyer one day to check a whole
    revision.

    Scoped to the SELLER's org. A buyer marking their own purchase delivered would be starting the clock
    that releases the seller's money before anything was sent.

    Args:
        sale_id (UUID):
        body (DeliverMarketplaceSaleBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceVendorSale
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            body=body,
        )
    ).parsed
