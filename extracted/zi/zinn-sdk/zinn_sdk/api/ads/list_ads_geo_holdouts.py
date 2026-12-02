from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_geo_holdouts_response_200 import ListAdsGeoHoldoutsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/geo-holdouts".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsGeoHoldoutsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsGeoHoldoutsResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAdsGeoHoldoutsResponse200]:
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
) -> Response[Error | ListAdsGeoHoldoutsResponse200]:
    """The account's geo hold-outs — incrementality tests by country (za-202).

     Gated on `ads.view`. Every geo hold-out of the connection (newest first, at most 200) and the
    customer's thresholds. Before a budget raise at or over the threshold, one country is held out of
    the campaign for `days`, resumed by its own Undo, and the account's real first-party sales are
    compared with their trend: `lift` (with the measured incrementality), `noLift`, or `inconclusive`
    with its `reason` (`tooFewSales`, `underpowered`, `noSignal`, `endedEarly`). Read from our own rows
    — never a network call (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsGeoHoldoutsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsGeoHoldoutsResponse200 | None:
    """The account's geo hold-outs — incrementality tests by country (za-202).

     Gated on `ads.view`. Every geo hold-out of the connection (newest first, at most 200) and the
    customer's thresholds. Before a budget raise at or over the threshold, one country is held out of
    the campaign for `days`, resumed by its own Undo, and the account's real first-party sales are
    compared with their trend: `lift` (with the measured incrementality), `noLift`, or `inconclusive`
    with its `reason` (`tooFewSales`, `underpowered`, `noSignal`, `endedEarly`). Read from our own rows
    — never a network call (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsGeoHoldoutsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsGeoHoldoutsResponse200]:
    """The account's geo hold-outs — incrementality tests by country (za-202).

     Gated on `ads.view`. Every geo hold-out of the connection (newest first, at most 200) and the
    customer's thresholds. Before a budget raise at or over the threshold, one country is held out of
    the campaign for `days`, resumed by its own Undo, and the account's real first-party sales are
    compared with their trend: `lift` (with the measured incrementality), `noLift`, or `inconclusive`
    with its `reason` (`tooFewSales`, `underpowered`, `noSignal`, `endedEarly`). Read from our own rows
    — never a network call (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsGeoHoldoutsResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsGeoHoldoutsResponse200 | None:
    """The account's geo hold-outs — incrementality tests by country (za-202).

     Gated on `ads.view`. Every geo hold-out of the connection (newest first, at most 200) and the
    customer's thresholds. Before a budget raise at or over the threshold, one country is held out of
    the campaign for `days`, resumed by its own Undo, and the account's real first-party sales are
    compared with their trend: `lift` (with the measured incrementality), `noLift`, or `inconclusive`
    with its `reason` (`tooFewSales`, `underpowered`, `noSignal`, `endedEarly`). Read from our own rows
    — never a network call (docs/1006 §80).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsGeoHoldoutsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
