from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.search_ads_call_numbers_response_200 import SearchAdsCallNumbersResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    country: str | Unset = "US",
    area_code: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["country"] = country

    params["area_code"] = area_code

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/call-numbers/available".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SearchAdsCallNumbersResponse200 | None:
    if response.status_code == 200:
        response_200 = SearchAdsCallNumbersResponse200.from_dict(response.json())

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
) -> Response[Error | SearchAdsCallNumbersResponse200]:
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
    country: str | Unset = "US",
    area_code: str | Unset = UNSET,
) -> Response[Error | SearchAdsCallNumbersResponse200]:
    """Local numbers the customer could buy, each at its measured price (za-160).

     Gated on `ads.view`. A read at the voice vendor (costs nothing): up to ten local voice numbers, each
    with the customer's first-month and monthly price in USD micros (the vendor's own `cost_information`
    plus the platform margin). Only countries whose call rates were measured are offered
    (`callCountryNotOffered`).

    Args:
        connection_id (UUID):
        country (str | Unset):  Default: 'US'.
        area_code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SearchAdsCallNumbersResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        country=country,
        area_code=area_code,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    country: str | Unset = "US",
    area_code: str | Unset = UNSET,
) -> Error | SearchAdsCallNumbersResponse200 | None:
    """Local numbers the customer could buy, each at its measured price (za-160).

     Gated on `ads.view`. A read at the voice vendor (costs nothing): up to ten local voice numbers, each
    with the customer's first-month and monthly price in USD micros (the vendor's own `cost_information`
    plus the platform margin). Only countries whose call rates were measured are offered
    (`callCountryNotOffered`).

    Args:
        connection_id (UUID):
        country (str | Unset):  Default: 'US'.
        area_code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SearchAdsCallNumbersResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        country=country,
        area_code=area_code,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    country: str | Unset = "US",
    area_code: str | Unset = UNSET,
) -> Response[Error | SearchAdsCallNumbersResponse200]:
    """Local numbers the customer could buy, each at its measured price (za-160).

     Gated on `ads.view`. A read at the voice vendor (costs nothing): up to ten local voice numbers, each
    with the customer's first-month and monthly price in USD micros (the vendor's own `cost_information`
    plus the platform margin). Only countries whose call rates were measured are offered
    (`callCountryNotOffered`).

    Args:
        connection_id (UUID):
        country (str | Unset):  Default: 'US'.
        area_code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SearchAdsCallNumbersResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        country=country,
        area_code=area_code,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    country: str | Unset = "US",
    area_code: str | Unset = UNSET,
) -> Error | SearchAdsCallNumbersResponse200 | None:
    """Local numbers the customer could buy, each at its measured price (za-160).

     Gated on `ads.view`. A read at the voice vendor (costs nothing): up to ten local voice numbers, each
    with the customer's first-month and monthly price in USD micros (the vendor's own `cost_information`
    plus the platform margin). Only countries whose call rates were measured are offered
    (`callCountryNotOffered`).

    Args:
        connection_id (UUID):
        country (str | Unset):  Default: 'US'.
        area_code (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SearchAdsCallNumbersResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            country=country,
            area_code=area_code,
        )
    ).parsed
