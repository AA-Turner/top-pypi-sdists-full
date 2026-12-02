from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_analytics_views_response_200 import ListAdsAnalyticsViewsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/analytics/views",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsAnalyticsViewsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsAnalyticsViewsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsAnalyticsViewsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListAdsAnalyticsViewsResponse200]:
    """The saved analytics views of the organisations the caller can see (za-286).

     Gated on `ads.view`. A saved view is a name over the `/ads/analytics` filters (`params`, exactly the
    analytics API's query parameters) and chart choices (`chart`: `metric`, `board`), shared by everyone
    in the organisation it was saved on. `org_id` narrows to that organisation. Ordered by organisation,
    then name.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAnalyticsViewsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListAdsAnalyticsViewsResponse200 | None:
    """The saved analytics views of the organisations the caller can see (za-286).

     Gated on `ads.view`. A saved view is a name over the `/ads/analytics` filters (`params`, exactly the
    analytics API's query parameters) and chart choices (`chart`: `metric`, `board`), shared by everyone
    in the organisation it was saved on. `org_id` narrows to that organisation. Ordered by organisation,
    then name.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAnalyticsViewsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListAdsAnalyticsViewsResponse200]:
    """The saved analytics views of the organisations the caller can see (za-286).

     Gated on `ads.view`. A saved view is a name over the `/ads/analytics` filters (`params`, exactly the
    analytics API's query parameters) and chart choices (`chart`: `metric`, `board`), shared by everyone
    in the organisation it was saved on. `org_id` narrows to that organisation. Ordered by organisation,
    then name.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAnalyticsViewsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | ListAdsAnalyticsViewsResponse200 | None:
    """The saved analytics views of the organisations the caller can see (za-286).

     Gated on `ads.view`. A saved view is a name over the `/ads/analytics` filters (`params`, exactly the
    analytics API's query parameters) and chart choices (`chart`: `metric`, `board`), shared by everyone
    in the organisation it was saved on. `org_id` narrows to that organisation. Ordered by organisation,
    then name.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAnalyticsViewsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
