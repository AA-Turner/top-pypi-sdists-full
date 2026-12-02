from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_google_ads_performance_settings import AdminGoogleAdsPerformanceSettings
from ...models.error import Error
from ...models.update_admin_google_ads_performance_settings_response_200 import (
    UpdateAdminGoogleAdsPerformanceSettingsResponse200,
)
from ...types import Response


def _get_kwargs(
    *,
    body: AdminGoogleAdsPerformanceSettings,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/google-ads/performance/settings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200 | None:
    if response.status_code == 200:
        response_200 = UpdateAdminGoogleAdsPerformanceSettingsResponse200.from_dict(response.json())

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
) -> Response[Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminGoogleAdsPerformanceSettings,
) -> Response[Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200]:
    """Change the account audit's rules, budgets and report address (audited).

     Audit action `google_ads.performance_settings`. `auto_negatives` lets the daily audit add a wasteful
    search term as an exact negative without a person; it is off by default. Requires
    `campaigns.manage`.

    Args:
        body (AdminGoogleAdsPerformanceSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AdminGoogleAdsPerformanceSettings,
) -> Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200 | None:
    """Change the account audit's rules, budgets and report address (audited).

     Audit action `google_ads.performance_settings`. `auto_negatives` lets the daily audit add a wasteful
    search term as an exact negative without a person; it is off by default. Requires
    `campaigns.manage`.

    Args:
        body (AdminGoogleAdsPerformanceSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminGoogleAdsPerformanceSettings,
) -> Response[Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200]:
    """Change the account audit's rules, budgets and report address (audited).

     Audit action `google_ads.performance_settings`. `auto_negatives` lets the daily audit add a wasteful
    search term as an exact negative without a person; it is off by default. Requires
    `campaigns.manage`.

    Args:
        body (AdminGoogleAdsPerformanceSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminGoogleAdsPerformanceSettings,
) -> Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200 | None:
    """Change the account audit's rules, budgets and report address (audited).

     Audit action `google_ads.performance_settings`. `auto_negatives` lets the daily audit add a wasteful
    search term as an exact negative without a person; it is off by default. Requires
    `campaigns.manage`.

    Args:
        body (AdminGoogleAdsPerformanceSettings):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpdateAdminGoogleAdsPerformanceSettingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
