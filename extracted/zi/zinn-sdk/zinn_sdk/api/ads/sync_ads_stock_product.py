from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sync_ads_stock_product_response_202 import SyncAdsStockProductResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    product_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/stock-pause/products/{product_id}/sync".format(
            connection_id=quote(str(connection_id), safe=""),
            product_id=quote(str(product_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SyncAdsStockProductResponse202 | None:
    if response.status_code == 202:
        response_202 = SyncAdsStockProductResponse202.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SyncAdsStockProductResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    product_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SyncAdsStockProductResponse202]:
    """Check now — reconcile one product's ads to its stock (za-N2).

     Gated on `ads.manage`; audit action `ads.stock_product_check` (`started`, OWNERFIX-D). Starts the
    product's Temporal workflow, which waits out any hold still running and then pauses or resumes its
    ads to match its current stock.

    Args:
        connection_id (UUID):
        product_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyncAdsStockProductResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        product_id=product_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    product_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SyncAdsStockProductResponse202 | None:
    """Check now — reconcile one product's ads to its stock (za-N2).

     Gated on `ads.manage`; audit action `ads.stock_product_check` (`started`, OWNERFIX-D). Starts the
    product's Temporal workflow, which waits out any hold still running and then pauses or resumes its
    ads to match its current stock.

    Args:
        connection_id (UUID):
        product_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyncAdsStockProductResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        product_id=product_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    product_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SyncAdsStockProductResponse202]:
    """Check now — reconcile one product's ads to its stock (za-N2).

     Gated on `ads.manage`; audit action `ads.stock_product_check` (`started`, OWNERFIX-D). Starts the
    product's Temporal workflow, which waits out any hold still running and then pauses or resumes its
    ads to match its current stock.

    Args:
        connection_id (UUID):
        product_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyncAdsStockProductResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        product_id=product_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    product_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SyncAdsStockProductResponse202 | None:
    """Check now — reconcile one product's ads to its stock (za-N2).

     Gated on `ads.manage`; audit action `ads.stock_product_check` (`started`, OWNERFIX-D). Starts the
    product's Temporal workflow, which waits out any hold still running and then pauses or resumes its
    ads to match its current stock.

    Args:
        connection_id (UUID):
        product_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyncAdsStockProductResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            product_id=product_id,
            client=client,
        )
    ).parsed
