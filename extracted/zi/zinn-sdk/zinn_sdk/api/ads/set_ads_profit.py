from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_profit import AdsProfit
from ...models.ads_profit_settings import AdsProfitSettings
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsProfitSettings,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/profit".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsProfit | Error | None:
    if response.status_code == 200:
        response_200 = AdsProfit.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsProfit | Error]:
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
    body: AdsProfitSettings,
) -> Response[AdsProfit | Error]:
    """Turn profit bidding on or off, set product costs and fee estimates.

     Gated on `ads.manage`; audit action `ads.profit_settings`. Every field is optional. `products`
    REPLACES the account's product costs as a whole (each `product_ref` once); `sources` sets the fee
    estimate of named checkout sources of THIS account. A cost change applies to sales that arrive after
    it: a sale keeps the margin it arrived with.

    Args:
        connection_id (UUID):
        body (AdsProfitSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProfit | Error]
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
    body: AdsProfitSettings,
) -> AdsProfit | Error | None:
    """Turn profit bidding on or off, set product costs and fee estimates.

     Gated on `ads.manage`; audit action `ads.profit_settings`. Every field is optional. `products`
    REPLACES the account's product costs as a whole (each `product_ref` once); `sources` sets the fee
    estimate of named checkout sources of THIS account. A cost change applies to sales that arrive after
    it: a sale keeps the margin it arrived with.

    Args:
        connection_id (UUID):
        body (AdsProfitSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProfit | Error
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
    body: AdsProfitSettings,
) -> Response[AdsProfit | Error]:
    """Turn profit bidding on or off, set product costs and fee estimates.

     Gated on `ads.manage`; audit action `ads.profit_settings`. Every field is optional. `products`
    REPLACES the account's product costs as a whole (each `product_ref` once); `sources` sets the fee
    estimate of named checkout sources of THIS account. A cost change applies to sales that arrive after
    it: a sale keeps the margin it arrived with.

    Args:
        connection_id (UUID):
        body (AdsProfitSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProfit | Error]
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
    body: AdsProfitSettings,
) -> AdsProfit | Error | None:
    """Turn profit bidding on or off, set product costs and fee estimates.

     Gated on `ads.manage`; audit action `ads.profit_settings`. Every field is optional. `products`
    REPLACES the account's product costs as a whole (each `product_ref` once); `sources` sets the fee
    estimate of named checkout sources of THIS account. A cost change applies to sales that arrive after
    it: a sale keeps the margin it arrived with.

    Args:
        connection_id (UUID):
        body (AdsProfitSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProfit | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
