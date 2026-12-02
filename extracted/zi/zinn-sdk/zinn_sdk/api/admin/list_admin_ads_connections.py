from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_platform import AdsPlatform
from ...models.error import Error
from ...models.list_admin_ads_connections_response_200 import ListAdminAdsConnectionsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    platform: AdsPlatform | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_platform: str | Unset = UNSET
    if not isinstance(platform, Unset):
        json_platform = platform.value

    params["platform"] = json_platform

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ads/connections",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdminAdsConnectionsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdminAdsConnectionsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ListAdminAdsConnectionsResponse200]:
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
    platform: AdsPlatform | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdminAdsConnectionsResponse200]:
    """Every ad-account connection, across organisations (staff).

     docs/1006. An organisation may connect MANY ad accounts per platform; each is one connection. The
    house connection (`house: true`) is the platform's own Google Ads account. `ops_today` is the
    connection's Google Ads API operations on the current Google day (midnight Pacific). Keyset-
    paginated by id (`after`, `next`). Requires `campaigns.view`.

    Args:
        org_id (UUID | Unset):
        platform (AdsPlatform | Unset): An advertising platform (docs/1006 §4.1).
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminAdsConnectionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        platform=platform,
        after=after,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    platform: AdsPlatform | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdminAdsConnectionsResponse200 | None:
    """Every ad-account connection, across organisations (staff).

     docs/1006. An organisation may connect MANY ad accounts per platform; each is one connection. The
    house connection (`house: true`) is the platform's own Google Ads account. `ops_today` is the
    connection's Google Ads API operations on the current Google day (midnight Pacific). Keyset-
    paginated by id (`after`, `next`). Requires `campaigns.view`.

    Args:
        org_id (UUID | Unset):
        platform (AdsPlatform | Unset): An advertising platform (docs/1006 §4.1).
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminAdsConnectionsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        platform=platform,
        after=after,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    platform: AdsPlatform | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListAdminAdsConnectionsResponse200]:
    """Every ad-account connection, across organisations (staff).

     docs/1006. An organisation may connect MANY ad accounts per platform; each is one connection. The
    house connection (`house: true`) is the platform's own Google Ads account. `ops_today` is the
    connection's Google Ads API operations on the current Google day (midnight Pacific). Keyset-
    paginated by id (`after`, `next`). Requires `campaigns.view`.

    Args:
        org_id (UUID | Unset):
        platform (AdsPlatform | Unset): An advertising platform (docs/1006 §4.1).
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdminAdsConnectionsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        platform=platform,
        after=after,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    platform: AdsPlatform | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListAdminAdsConnectionsResponse200 | None:
    """Every ad-account connection, across organisations (staff).

     docs/1006. An organisation may connect MANY ad accounts per platform; each is one connection. The
    house connection (`house: true`) is the platform's own Google Ads account. `ops_today` is the
    connection's Google Ads API operations on the current Google day (midnight Pacific). Keyset-
    paginated by id (`after`, `next`). Requires `campaigns.view`.

    Args:
        org_id (UUID | Unset):
        platform (AdsPlatform | Unset): An advertising platform (docs/1006 §4.1).
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdminAdsConnectionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            platform=platform,
            after=after,
            limit=limit,
        )
    ).parsed
