from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_admin_ads_usage_response_200 import GetAdminAdsUsageResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    days: int | Unset = 30,
    connection_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["days"] = days

    json_connection_id: str | Unset = UNSET
    if not isinstance(connection_id, Unset):
        json_connection_id = str(connection_id)
    params["connection_id"] = json_connection_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ads/usage",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdminAdsUsageResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdminAdsUsageResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdminAdsUsageResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
    connection_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdminAdsUsageResponse200]:
    """Google Ads API operations per day, per Cloud project and connection (staff).

     docs/1006. Google's allowance is per Google Cloud project (the project owning the OAuth client a
    request is sent with): `projects` has one entry per registered project — the house's `pbn-ltd-apps`
    (Basic, shared with V1, so V2's `budget` is its share) and the customers' `zinn-ads` (its own Basic
    allowance) — each with its cap, today's operations and its daily history. A run that would pass a
    project's budget waits for Google's reset rather than failing (`deferred` counts refused requests).
    The history is kept — the evidence for re-applying that project to Standard access. B11: `top` lists
    today's busiest accounts, `exhausted` counts requests Google itself refused with RESOURCE_EXHAUSTED,
    and `background_limit` is where scheduled audits stop so the rest stays free for customer-initiated
    requests (docs/1006 §28). Requires `campaigns.view`.

    Args:
        days (int | Unset):  Default: 30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminAdsUsageResponse200]
    """

    kwargs = _get_kwargs(
        days=days,
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
    connection_id: UUID | Unset = UNSET,
) -> Error | GetAdminAdsUsageResponse200 | None:
    """Google Ads API operations per day, per Cloud project and connection (staff).

     docs/1006. Google's allowance is per Google Cloud project (the project owning the OAuth client a
    request is sent with): `projects` has one entry per registered project — the house's `pbn-ltd-apps`
    (Basic, shared with V1, so V2's `budget` is its share) and the customers' `zinn-ads` (its own Basic
    allowance) — each with its cap, today's operations and its daily history. A run that would pass a
    project's budget waits for Google's reset rather than failing (`deferred` counts refused requests).
    The history is kept — the evidence for re-applying that project to Standard access. B11: `top` lists
    today's busiest accounts, `exhausted` counts requests Google itself refused with RESOURCE_EXHAUSTED,
    and `background_limit` is where scheduled audits stop so the rest stays free for customer-initiated
    requests (docs/1006 §28). Requires `campaigns.view`.

    Args:
        days (int | Unset):  Default: 30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminAdsUsageResponse200
    """

    return sync_detailed(
        client=client,
        days=days,
        connection_id=connection_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
    connection_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdminAdsUsageResponse200]:
    """Google Ads API operations per day, per Cloud project and connection (staff).

     docs/1006. Google's allowance is per Google Cloud project (the project owning the OAuth client a
    request is sent with): `projects` has one entry per registered project — the house's `pbn-ltd-apps`
    (Basic, shared with V1, so V2's `budget` is its share) and the customers' `zinn-ads` (its own Basic
    allowance) — each with its cap, today's operations and its daily history. A run that would pass a
    project's budget waits for Google's reset rather than failing (`deferred` counts refused requests).
    The history is kept — the evidence for re-applying that project to Standard access. B11: `top` lists
    today's busiest accounts, `exhausted` counts requests Google itself refused with RESOURCE_EXHAUSTED,
    and `background_limit` is where scheduled audits stop so the rest stays free for customer-initiated
    requests (docs/1006 §28). Requires `campaigns.view`.

    Args:
        days (int | Unset):  Default: 30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdminAdsUsageResponse200]
    """

    kwargs = _get_kwargs(
        days=days,
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    days: int | Unset = 30,
    connection_id: UUID | Unset = UNSET,
) -> Error | GetAdminAdsUsageResponse200 | None:
    """Google Ads API operations per day, per Cloud project and connection (staff).

     docs/1006. Google's allowance is per Google Cloud project (the project owning the OAuth client a
    request is sent with): `projects` has one entry per registered project — the house's `pbn-ltd-apps`
    (Basic, shared with V1, so V2's `budget` is its share) and the customers' `zinn-ads` (its own Basic
    allowance) — each with its cap, today's operations and its daily history. A run that would pass a
    project's budget waits for Google's reset rather than failing (`deferred` counts refused requests).
    The history is kept — the evidence for re-applying that project to Standard access. B11: `top` lists
    today's busiest accounts, `exhausted` counts requests Google itself refused with RESOURCE_EXHAUSTED,
    and `background_limit` is where scheduled audits stop so the rest stays free for customer-initiated
    requests (docs/1006 §28). Requires `campaigns.view`.

    Args:
        days (int | Unset):  Default: 30.
        connection_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdminAdsUsageResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            days=days,
            connection_id=connection_id,
        )
    ).parsed
