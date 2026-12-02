from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_order_dispute import MarketplaceOrderDispute
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/orders/{sale_id}/dispute".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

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
) -> Response[Error | MarketplaceOrderDispute]:
    """The dispute on an order, and whether the buyer may raise one.

     W43-74 (D25235). Either party reads it — the seller must see the buyer's reason to answer it in the
    order chat. `can_raise` uses the same rule the POST enforces: an order is disputable once delivered,
    while a revision is requested, once its delivery date has passed, or when an asset-transfer handover
    item is flagged. Staff identities are never included.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderDispute]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceOrderDispute | None:
    """The dispute on an order, and whether the buyer may raise one.

     W43-74 (D25235). Either party reads it — the seller must see the buyer's reason to answer it in the
    order chat. `can_raise` uses the same rule the POST enforces: an order is disputable once delivered,
    while a revision is requested, once its delivery date has passed, or when an asset-transfer handover
    item is flagged. Staff identities are never included.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceOrderDispute
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceOrderDispute]:
    """The dispute on an order, and whether the buyer may raise one.

     W43-74 (D25235). Either party reads it — the seller must see the buyer's reason to answer it in the
    order chat. `can_raise` uses the same rule the POST enforces: an order is disputable once delivered,
    while a revision is requested, once its delivery date has passed, or when an asset-transfer handover
    item is flagged. Staff identities are never included.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderDispute]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceOrderDispute | None:
    """The dispute on an order, and whether the buyer may raise one.

     W43-74 (D25235). Either party reads it — the seller must see the buyer's reason to answer it in the
    order chat. `can_raise` uses the same rule the POST enforces: an order is disputable once delivered,
    while a revision is requested, once its delivery date has passed, or when an asset-transfer handover
    item is flagged. Staff identities are never included.

    Args:
        sale_id (UUID):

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
        )
    ).parsed
