from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_ads_stock_store_body import CreateAdsStockStoreBody
from ...models.create_ads_stock_store_response_201 import CreateAdsStockStoreResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: CreateAdsStockStoreBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/stock-pause/stores".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateAdsStockStoreResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateAdsStockStoreResponse201.from_dict(response.json())

        return response_201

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreateAdsStockStoreResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsStockStoreBody,
) -> Response[CreateAdsStockStoreResponse201 | Error]:
    """Connect a WooCommerce shop for the out-of-stock pause (za-N2).

     Gated on `ads.manage`, audit-logged. Returns the shop with OUR webhook URL and the secret to paste
    into WooCommerce → Settings → Advanced → Webhooks (topic "Product updated", API version WP REST API
    Integration v3). The secret is derived, never stored, and can be shown again with `…/secret`. `422
    stockStoreUrl` for an address that is not a web address, `stockStoreExists` for a shop already
    connected.

    Args:
        connection_id (UUID):
        body (CreateAdsStockStoreBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsStockStoreResponse201 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsStockStoreBody,
) -> CreateAdsStockStoreResponse201 | Error | None:
    """Connect a WooCommerce shop for the out-of-stock pause (za-N2).

     Gated on `ads.manage`, audit-logged. Returns the shop with OUR webhook URL and the secret to paste
    into WooCommerce → Settings → Advanced → Webhooks (topic "Product updated", API version WP REST API
    Integration v3). The secret is derived, never stored, and can be shown again with `…/secret`. `422
    stockStoreUrl` for an address that is not a web address, `stockStoreExists` for a shop already
    connected.

    Args:
        connection_id (UUID):
        body (CreateAdsStockStoreBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsStockStoreResponse201 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsStockStoreBody,
) -> Response[CreateAdsStockStoreResponse201 | Error]:
    """Connect a WooCommerce shop for the out-of-stock pause (za-N2).

     Gated on `ads.manage`, audit-logged. Returns the shop with OUR webhook URL and the secret to paste
    into WooCommerce → Settings → Advanced → Webhooks (topic "Product updated", API version WP REST API
    Integration v3). The secret is derived, never stored, and can be shown again with `…/secret`. `422
    stockStoreUrl` for an address that is not a web address, `stockStoreExists` for a shop already
    connected.

    Args:
        connection_id (UUID):
        body (CreateAdsStockStoreBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateAdsStockStoreResponse201 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateAdsStockStoreBody,
) -> CreateAdsStockStoreResponse201 | Error | None:
    """Connect a WooCommerce shop for the out-of-stock pause (za-N2).

     Gated on `ads.manage`, audit-logged. Returns the shop with OUR webhook URL and the secret to paste
    into WooCommerce → Settings → Advanced → Webhooks (topic "Product updated", API version WP REST API
    Integration v3). The secret is derived, never stored, and can be shown again with `…/secret`. `422
    stockStoreUrl` for an address that is not a web address, `stockStoreExists` for a shop already
    connected.

    Args:
        connection_id (UUID):
        body (CreateAdsStockStoreBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateAdsStockStoreResponse201 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
