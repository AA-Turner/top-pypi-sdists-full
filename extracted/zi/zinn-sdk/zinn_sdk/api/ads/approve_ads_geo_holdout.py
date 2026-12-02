from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.approve_ads_geo_holdout_response_200 import ApproveAdsGeoHoldoutResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    holdout_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/geo-holdouts/{holdout_id}/approve".format(
            connection_id=quote(str(connection_id), safe=""),
            holdout_id=quote(str(holdout_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApproveAdsGeoHoldoutResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ApproveAdsGeoHoldoutResponse200.from_dict(response.json())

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
) -> Response[ApproveAdsGeoHoldoutResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    holdout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApproveAdsGeoHoldoutResponse200 | Error]:
    """Approve a proposed geo hold-out (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_approve`. Approves the hold-out change (a
    negative location on the campaign, with its Undo) and starts the test's durable timer in Temporal;
    the country resumes on its own at the end. `422 geoHoldoutState` when the test is not proposed.

    Args:
        connection_id (UUID):
        holdout_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApproveAdsGeoHoldoutResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        holdout_id=holdout_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    holdout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ApproveAdsGeoHoldoutResponse200 | Error | None:
    """Approve a proposed geo hold-out (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_approve`. Approves the hold-out change (a
    negative location on the campaign, with its Undo) and starts the test's durable timer in Temporal;
    the country resumes on its own at the end. `422 geoHoldoutState` when the test is not proposed.

    Args:
        connection_id (UUID):
        holdout_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApproveAdsGeoHoldoutResponse200 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        holdout_id=holdout_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    holdout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApproveAdsGeoHoldoutResponse200 | Error]:
    """Approve a proposed geo hold-out (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_approve`. Approves the hold-out change (a
    negative location on the campaign, with its Undo) and starts the test's durable timer in Temporal;
    the country resumes on its own at the end. `422 geoHoldoutState` when the test is not proposed.

    Args:
        connection_id (UUID):
        holdout_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApproveAdsGeoHoldoutResponse200 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        holdout_id=holdout_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    holdout_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ApproveAdsGeoHoldoutResponse200 | Error | None:
    """Approve a proposed geo hold-out (za-202).

     Gated on `ads.manage`; audit action `ads.geo_holdout_approve`. Approves the hold-out change (a
    negative location on the campaign, with its Undo) and starts the test's durable timer in Temporal;
    the country resumes on its own at the end. `422 geoHoldoutState` when the test is not proposed.

    Args:
        connection_id (UUID):
        holdout_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApproveAdsGeoHoldoutResponse200 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            holdout_id=holdout_id,
            client=client,
        )
    ).parsed
