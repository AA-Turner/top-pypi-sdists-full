from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.move_marketplace_order_zinn_asset_response_200 import MoveMarketplaceOrderZinnAssetResponse200
from ...types import Response


def _get_kwargs(
    sale_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/orders/{sale_id}/zinn-asset".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MoveMarketplaceOrderZinnAssetResponse200 | None:
    if response.status_code == 200:
        response_200 = MoveMarketplaceOrderZinnAssetResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MoveMarketplaceOrderZinnAssetResponse200]:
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
) -> Response[Error | MoveMarketplaceOrderZinnAssetResponse200]:
    """Move the sold site or domain into the buyer's account again, after a refusal.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The move
    runs by itself when the sale is created; this runs it again once whatever it named has been fixed.
    Either party may call it; it only ever moves the asset towards the buyer. A refusal is a `200` with
    `outcome: refused` and the reason — the reason is also written onto the order's checklist row, and
    an error status would roll that record back.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MoveMarketplaceOrderZinnAssetResponse200]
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
) -> Error | MoveMarketplaceOrderZinnAssetResponse200 | None:
    """Move the sold site or domain into the buyer's account again, after a refusal.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The move
    runs by itself when the sale is created; this runs it again once whatever it named has been fixed.
    Either party may call it; it only ever moves the asset towards the buyer. A refusal is a `200` with
    `outcome: refused` and the reason — the reason is also written onto the order's checklist row, and
    an error status would roll that record back.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MoveMarketplaceOrderZinnAssetResponse200
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MoveMarketplaceOrderZinnAssetResponse200]:
    """Move the sold site or domain into the buyer's account again, after a refusal.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The move
    runs by itself when the sale is created; this runs it again once whatever it named has been fixed.
    Either party may call it; it only ever moves the asset towards the buyer. A refusal is a `200` with
    `outcome: refused` and the reason — the reason is also written onto the order's checklist row, and
    an error status would roll that record back.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MoveMarketplaceOrderZinnAssetResponse200]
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
) -> Error | MoveMarketplaceOrderZinnAssetResponse200 | None:
    """Move the sold site or domain into the buyer's account again, after a refusal.

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. The move
    runs by itself when the sale is created; this runs it again once whatever it named has been fixed.
    Either party may call it; it only ever moves the asset towards the buyer. A refusal is a `200` with
    `outcome: refused` and the reason — the reason is also written onto the order's checklist row, and
    an error status would roll that record back.

    Args:
        sale_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MoveMarketplaceOrderZinnAssetResponse200
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
        )
    ).parsed
