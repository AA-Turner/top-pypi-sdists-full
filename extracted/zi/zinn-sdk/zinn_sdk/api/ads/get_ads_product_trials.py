from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_product_trials import AdsProductTrials
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/product-trials".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsProductTrials | Error | None:
    if response.status_code == 200:
        response_200 = AdsProductTrials.from_dict(response.json())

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
) -> Response[AdsProductTrials | Error]:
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
) -> Response[AdsProductTrials | Error]:
    """Each product's free-trial length, our recommendation, and the longest trial.

     Gated on `ads.view` (docs/1006 §83, za-100). Every product the account is known to sell (its sales
    and trials, its product costs, its own choices) with its free-trial length: `0` = no free trial,
    else 7, 14 or 30 days. A product with no choice of its own follows `recommended_days` (our
    recommendation for the account's business type) and reads `custom: false`. The autopilot judges
    SALES only after a trial has ended: a conversion still inside its trial counts as pending, never as
    a failure; a campaign (which carries no product) waits for `longest_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProductTrials | Error]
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
) -> AdsProductTrials | Error | None:
    """Each product's free-trial length, our recommendation, and the longest trial.

     Gated on `ads.view` (docs/1006 §83, za-100). Every product the account is known to sell (its sales
    and trials, its product costs, its own choices) with its free-trial length: `0` = no free trial,
    else 7, 14 or 30 days. A product with no choice of its own follows `recommended_days` (our
    recommendation for the account's business type) and reads `custom: false`. The autopilot judges
    SALES only after a trial has ended: a conversion still inside its trial counts as pending, never as
    a failure; a campaign (which carries no product) waits for `longest_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProductTrials | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsProductTrials | Error]:
    """Each product's free-trial length, our recommendation, and the longest trial.

     Gated on `ads.view` (docs/1006 §83, za-100). Every product the account is known to sell (its sales
    and trials, its product costs, its own choices) with its free-trial length: `0` = no free trial,
    else 7, 14 or 30 days. A product with no choice of its own follows `recommended_days` (our
    recommendation for the account's business type) and reads `custom: false`. The autopilot judges
    SALES only after a trial has ended: a conversion still inside its trial counts as pending, never as
    a failure; a campaign (which carries no product) waits for `longest_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProductTrials | Error]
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
) -> AdsProductTrials | Error | None:
    """Each product's free-trial length, our recommendation, and the longest trial.

     Gated on `ads.view` (docs/1006 §83, za-100). Every product the account is known to sell (its sales
    and trials, its product costs, its own choices) with its free-trial length: `0` = no free trial,
    else 7, 14 or 30 days. A product with no choice of its own follows `recommended_days` (our
    recommendation for the account's business type) and reads `custom: false`. The autopilot judges
    SALES only after a trial has ended: a conversion still inside its trial counts as pending, never as
    a failure; a campaign (which carries no product) waits for `longest_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProductTrials | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
