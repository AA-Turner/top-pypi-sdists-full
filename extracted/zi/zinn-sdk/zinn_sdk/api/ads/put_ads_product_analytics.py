from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_product_analytics_in import AdsProductAnalyticsIn
from ...models.ads_product_source import AdsProductSource
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: AdsProductAnalyticsIn,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/product-analytics".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsProductSource | Error | None:
    if response.status_code == 200:
        response_200 = AdsProductSource.from_dict(response.json())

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
) -> Response[AdsProductSource | Error]:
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
    body: AdsProductAnalyticsIn,
) -> Response[AdsProductSource | Error]:
    """Connect or update the product analytics project (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_connected`. The project's personal API
    key is checked against the vendor once, then kept in Vault only. At least one of the stage event
    names is required. A vendor refusal answers 422 with `failure` (which kind of failure, whose key,
    where to fix it — CLAUDE.md §2.57); nothing is stored.

    Args:
        connection_id (UUID):
        body (AdsProductAnalyticsIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProductSource | Error]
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
    body: AdsProductAnalyticsIn,
) -> AdsProductSource | Error | None:
    """Connect or update the product analytics project (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_connected`. The project's personal API
    key is checked against the vendor once, then kept in Vault only. At least one of the stage event
    names is required. A vendor refusal answers 422 with `failure` (which kind of failure, whose key,
    where to fix it — CLAUDE.md §2.57); nothing is stored.

    Args:
        connection_id (UUID):
        body (AdsProductAnalyticsIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProductSource | Error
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
    body: AdsProductAnalyticsIn,
) -> Response[AdsProductSource | Error]:
    """Connect or update the product analytics project (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_connected`. The project's personal API
    key is checked against the vendor once, then kept in Vault only. At least one of the stage event
    names is required. A vendor refusal answers 422 with `failure` (which kind of failure, whose key,
    where to fix it — CLAUDE.md §2.57); nothing is stored.

    Args:
        connection_id (UUID):
        body (AdsProductAnalyticsIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsProductSource | Error]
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
    body: AdsProductAnalyticsIn,
) -> AdsProductSource | Error | None:
    """Connect or update the product analytics project (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_connected`. The project's personal API
    key is checked against the vendor once, then kept in Vault only. At least one of the stage event
    names is required. A vendor refusal answers 422 with `failure` (which kind of failure, whose key,
    where to fix it — CLAUDE.md §2.57); nothing is stored.

    Args:
        connection_id (UUID):
        body (AdsProductAnalyticsIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsProductSource | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
