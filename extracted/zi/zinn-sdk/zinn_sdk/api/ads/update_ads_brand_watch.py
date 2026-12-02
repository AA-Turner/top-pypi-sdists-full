from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.update_ads_brand_watch_body import UpdateAdsBrandWatchBody
from ...models.update_ads_brand_watch_response_200 import UpdateAdsBrandWatchResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: UpdateAdsBrandWatchBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/ads/connections/{connection_id}/brand-watch".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdsBrandWatchResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdsBrandWatchResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateAdsBrandWatchResponse200]:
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
    body: UpdateAdsBrandWatchBody,
) -> Response[Error | UpdateAdsBrandWatchResponse200]:
    """Edit the competitor watch — switch, thresholds, extra brand terms (za-N9).

     Gated on `ads.manage`; audit action `ads.brand_watch_update`. Every threshold is the customer's: a
    whole number inside its bounds, or `null` to reset it to Recommended. `terms` replaces the extra
    brand terms (lower-cased, de-duplicated; the build plan's brand is always watched). `422
    brandWatchInvalid` names the field (unknown fields are refused).

    Args:
        connection_id (UUID):
        body (UpdateAdsBrandWatchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsBrandWatchResponse200]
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
    body: UpdateAdsBrandWatchBody,
) -> Error | UpdateAdsBrandWatchResponse200 | None:
    """Edit the competitor watch — switch, thresholds, extra brand terms (za-N9).

     Gated on `ads.manage`; audit action `ads.brand_watch_update`. Every threshold is the customer's: a
    whole number inside its bounds, or `null` to reset it to Recommended. `terms` replaces the extra
    brand terms (lower-cased, de-duplicated; the build plan's brand is always watched). `422
    brandWatchInvalid` names the field (unknown fields are refused).

    Args:
        connection_id (UUID):
        body (UpdateAdsBrandWatchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsBrandWatchResponse200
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
    body: UpdateAdsBrandWatchBody,
) -> Response[Error | UpdateAdsBrandWatchResponse200]:
    """Edit the competitor watch — switch, thresholds, extra brand terms (za-N9).

     Gated on `ads.manage`; audit action `ads.brand_watch_update`. Every threshold is the customer's: a
    whole number inside its bounds, or `null` to reset it to Recommended. `terms` replaces the extra
    brand terms (lower-cased, de-duplicated; the build plan's brand is always watched). `422
    brandWatchInvalid` names the field (unknown fields are refused).

    Args:
        connection_id (UUID):
        body (UpdateAdsBrandWatchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdsBrandWatchResponse200]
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
    body: UpdateAdsBrandWatchBody,
) -> Error | UpdateAdsBrandWatchResponse200 | None:
    """Edit the competitor watch — switch, thresholds, extra brand terms (za-N9).

     Gated on `ads.manage`; audit action `ads.brand_watch_update`. Every threshold is the customer's: a
    whole number inside its bounds, or `null` to reset it to Recommended. `terms` replaces the extra
    brand terms (lower-cased, de-duplicated; the build plan's brand is always watched). `422
    brandWatchInvalid` names the field (unknown fields are refused).

    Args:
        connection_id (UUID):
        body (UpdateAdsBrandWatchBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdsBrandWatchResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
