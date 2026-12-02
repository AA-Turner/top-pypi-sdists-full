from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_product_analytics import AdsProductAnalytics
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/product-analytics".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsProductAnalytics | Error | None:
    if response.status_code == 200:
        response_200 = AdsProductAnalytics.from_dict(response.json())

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
) -> Response[AdsProductAnalytics | Error]:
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
) -> Response[AdsProductAnalytics | Error]:
    """The customer's product analytics source and the lead quality it measures (za-190).

     Gated on `ads.view` (za-190, docs/1006 §71). The connected product analytics project (PostHog, `us`
    or `eu` cloud) whose events tell the ads truth which clicks became sign-ups, activations, day-7 and
    day-30 retained people and upgrades. `source` is `null` until one is connected; the key is never
    returned (`has_key`). `quality` is per keyword and country, read from stored rows — never a network
    call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProductAnalytics | Error]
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
) -> AdsProductAnalytics | Error | None:
    """The customer's product analytics source and the lead quality it measures (za-190).

     Gated on `ads.view` (za-190, docs/1006 §71). The connected product analytics project (PostHog, `us`
    or `eu` cloud) whose events tell the ads truth which clicks became sign-ups, activations, day-7 and
    day-30 retained people and upgrades. `source` is `null` until one is connected; the key is never
    returned (`has_key`). `quality` is per keyword and country, read from stored rows — never a network
    call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProductAnalytics | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsProductAnalytics | Error]:
    """The customer's product analytics source and the lead quality it measures (za-190).

     Gated on `ads.view` (za-190, docs/1006 §71). The connected product analytics project (PostHog, `us`
    or `eu` cloud) whose events tell the ads truth which clicks became sign-ups, activations, day-7 and
    day-30 retained people and upgrades. `source` is `null` until one is connected; the key is never
    returned (`has_key`). `quality` is per keyword and country, read from stored rows — never a network
    call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProductAnalytics | Error]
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
) -> AdsProductAnalytics | Error | None:
    """The customer's product analytics source and the lead quality it measures (za-190).

     Gated on `ads.view` (za-190, docs/1006 §71). The connected product analytics project (PostHog, `us`
    or `eu` cloud) whose events tell the ads truth which clicks became sign-ups, activations, day-7 and
    day-30 retained people and upgrades. `source` is `null` until one is connected; the key is never
    returned (`has_key`). `quality` is per keyword and country, read from stored rows — never a network
    call in the request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProductAnalytics | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
