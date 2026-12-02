from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.run_admin_google_ads_performance_audit_response_202 import RunAdminGoogleAdsPerformanceAuditResponse202
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/google-ads/performance/audit",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RunAdminGoogleAdsPerformanceAuditResponse202 | None:
    if response.status_code == 202:
        response_202 = RunAdminGoogleAdsPerformanceAuditResponse202.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RunAdminGoogleAdsPerformanceAuditResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RunAdminGoogleAdsPerformanceAuditResponse202]:
    """Run the Google Ads account audit now (audited).

     Starts the daily `AdsAccountAuditWorkflow` now (Temporal). Refused with 422 when no Google Ads
    account is connected. Audit action `google_ads.performance_audit`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunAdminGoogleAdsPerformanceAuditResponse202]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | RunAdminGoogleAdsPerformanceAuditResponse202 | None:
    """Run the Google Ads account audit now (audited).

     Starts the daily `AdsAccountAuditWorkflow` now (Temporal). Refused with 422 when no Google Ads
    account is connected. Audit action `google_ads.performance_audit`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunAdminGoogleAdsPerformanceAuditResponse202
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RunAdminGoogleAdsPerformanceAuditResponse202]:
    """Run the Google Ads account audit now (audited).

     Starts the daily `AdsAccountAuditWorkflow` now (Temporal). Refused with 422 when no Google Ads
    account is connected. Audit action `google_ads.performance_audit`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RunAdminGoogleAdsPerformanceAuditResponse202]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | RunAdminGoogleAdsPerformanceAuditResponse202 | None:
    """Run the Google Ads account audit now (audited).

     Starts the daily `AdsAccountAuditWorkflow` now (Temporal). Refused with 422 when no Google Ads
    account is connected. Audit action `google_ads.performance_audit`. Requires `campaigns.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RunAdminGoogleAdsPerformanceAuditResponse202
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
