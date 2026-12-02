from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_account_connection import AdsAccountConnection
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/warm-start/end".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsAccountConnection | Error | None:
    if response.status_code == 200:
        response_200 = AdsAccountConnection.from_dict(response.json())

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
) -> Response[AdsAccountConnection | Error]:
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
) -> Response[AdsAccountConnection | Error]:
    """End a new ad account's learning period early.

     za-264. Gated on `ads.manage`; audit action `ads.warm_start_end`. A new Google connection learns for
    14 days (`warm_start_until`): its automatic changes are proposed for a person, and no bid-strategy
    switch is made by itself. Ending it sends the automatic changes by themselves from now on, each with
    its Undo. Refuses `notInWarmStart` when the account is not learning. Returns the connection.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountConnection | Error]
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
) -> AdsAccountConnection | Error | None:
    """End a new ad account's learning period early.

     za-264. Gated on `ads.manage`; audit action `ads.warm_start_end`. A new Google connection learns for
    14 days (`warm_start_until`): its automatic changes are proposed for a person, and no bid-strategy
    switch is made by itself. Ending it sends the automatic changes by themselves from now on, each with
    its Undo. Refuses `notInWarmStart` when the account is not learning. Returns the connection.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountConnection | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsAccountConnection | Error]:
    """End a new ad account's learning period early.

     za-264. Gated on `ads.manage`; audit action `ads.warm_start_end`. A new Google connection learns for
    14 days (`warm_start_until`): its automatic changes are proposed for a person, and no bid-strategy
    switch is made by itself. Ending it sends the automatic changes by themselves from now on, each with
    its Undo. Refuses `notInWarmStart` when the account is not learning. Returns the connection.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountConnection | Error]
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
) -> AdsAccountConnection | Error | None:
    """End a new ad account's learning period early.

     za-264. Gated on `ads.manage`; audit action `ads.warm_start_end`. A new Google connection learns for
    14 days (`warm_start_until`): its automatic changes are proposed for a person, and no bid-strategy
    switch is made by itself. Ending it sends the automatic changes by themselves from now on, each with
    its Undo. Refuses `notInWarmStart` when the account is not learning. Returns the connection.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountConnection | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
