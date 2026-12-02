from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.rotate_ads_stock_store_secret_response_200 import RotateAdsStockStoreSecretResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    store_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/stock-pause/stores/{store_id}/secret/rotate".format(
            connection_id=quote(str(connection_id), safe=""),
            store_id=quote(str(store_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RotateAdsStockStoreSecretResponse200 | None:
    if response.status_code == 200:
        response_200 = RotateAdsStockStoreSecretResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RotateAdsStockStoreSecretResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RotateAdsStockStoreSecretResponse200]:
    """Rotate a shop's webhook secret (OWNERFIX-C).

     Gated on `ads.manage`; audit action `ads.stock_store_secret_rotated` (the generation and the window
    end only, never a secret). Issues the next generation's secret and returns it; paste it into
    WooCommerce. The previous secret still verifies deliveries until `previous_valid_until` (24 hours),
    then stops; rotating again inside that window retires the older secret at once. Still derived, never
    stored.

    Args:
        connection_id (UUID):
        store_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RotateAdsStockStoreSecretResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        store_id=store_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RotateAdsStockStoreSecretResponse200 | None:
    """Rotate a shop's webhook secret (OWNERFIX-C).

     Gated on `ads.manage`; audit action `ads.stock_store_secret_rotated` (the generation and the window
    end only, never a secret). Issues the next generation's secret and returns it; paste it into
    WooCommerce. The previous secret still verifies deliveries until `previous_valid_until` (24 hours),
    then stops; rotating again inside that window retires the older secret at once. Still derived, never
    stored.

    Args:
        connection_id (UUID):
        store_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RotateAdsStockStoreSecretResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        store_id=store_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RotateAdsStockStoreSecretResponse200]:
    """Rotate a shop's webhook secret (OWNERFIX-C).

     Gated on `ads.manage`; audit action `ads.stock_store_secret_rotated` (the generation and the window
    end only, never a secret). Issues the next generation's secret and returns it; paste it into
    WooCommerce. The previous secret still verifies deliveries until `previous_valid_until` (24 hours),
    then stops; rotating again inside that window retires the older secret at once. Still derived, never
    stored.

    Args:
        connection_id (UUID):
        store_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RotateAdsStockStoreSecretResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        store_id=store_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RotateAdsStockStoreSecretResponse200 | None:
    """Rotate a shop's webhook secret (OWNERFIX-C).

     Gated on `ads.manage`; audit action `ads.stock_store_secret_rotated` (the generation and the window
    end only, never a secret). Issues the next generation's secret and returns it; paste it into
    WooCommerce. The previous secret still verifies deliveries until `previous_valid_until` (24 hours),
    then stops; rotating again inside that window retires the older secret at once. Still derived, never
    stored.

    Args:
        connection_id (UUID):
        store_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RotateAdsStockStoreSecretResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            store_id=store_id,
            client=client,
        )
    ).parsed
