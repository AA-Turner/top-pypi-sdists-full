from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_ads_stock_pause_body import UpdateAdsStockPauseBody
from ...models.update_ads_stock_pause_response_200 import UpdateAdsStockPauseResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: UpdateAdsStockPauseBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}/stock-pause".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsStockPauseResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsStockPauseResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateAdsStockPauseResponse200]:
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
    body: UpdateAdsStockPauseBody,
) -> Response[Error | UpdateAdsStockPauseResponse200]:
    """Change the out-of-stock pause settings, or reset them to Recommended (za-N2).

     Gated on `ads.manage`, audit-logged with the before and after values. Every number is the customer's
    own (owner 2026-10-30); `reset: true` puts each back to our Recommended value. Switching
    `stock_pause_auto` off resumes every ad it is holding paused. `422 stockInvalid` for an unknown
    field or a value outside its bounds.

    Args:
        connection_id (UUID):
        body (UpdateAdsStockPauseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsStockPauseResponse200]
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
    body: UpdateAdsStockPauseBody,
) -> Error | UpdateAdsStockPauseResponse200 | None:
    """Change the out-of-stock pause settings, or reset them to Recommended (za-N2).

     Gated on `ads.manage`, audit-logged with the before and after values. Every number is the customer's
    own (owner 2026-10-30); `reset: true` puts each back to our Recommended value. Switching
    `stock_pause_auto` off resumes every ad it is holding paused. `422 stockInvalid` for an unknown
    field or a value outside its bounds.

    Args:
        connection_id (UUID):
        body (UpdateAdsStockPauseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsStockPauseResponse200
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
    body: UpdateAdsStockPauseBody,
) -> Response[Error | UpdateAdsStockPauseResponse200]:
    """Change the out-of-stock pause settings, or reset them to Recommended (za-N2).

     Gated on `ads.manage`, audit-logged with the before and after values. Every number is the customer's
    own (owner 2026-10-30); `reset: true` puts each back to our Recommended value. Switching
    `stock_pause_auto` off resumes every ad it is holding paused. `422 stockInvalid` for an unknown
    field or a value outside its bounds.

    Args:
        connection_id (UUID):
        body (UpdateAdsStockPauseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsStockPauseResponse200]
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
    body: UpdateAdsStockPauseBody,
) -> Error | UpdateAdsStockPauseResponse200 | None:
    """Change the out-of-stock pause settings, or reset them to Recommended (za-N2).

     Gated on `ads.manage`, audit-logged with the before and after values. Every number is the customer's
    own (owner 2026-10-30); `reset: true` puts each back to our Recommended value. Switching
    `stock_pause_auto` off resumes every ad it is holding paused. `422 stockInvalid` for an unknown
    field or a value outside its bounds.

    Args:
        connection_id (UUID):
        body (UpdateAdsStockPauseBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsStockPauseResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
