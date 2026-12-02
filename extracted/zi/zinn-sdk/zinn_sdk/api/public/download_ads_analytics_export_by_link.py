from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/ads/analytics/export/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 410:
        response_410 = Error.from_dict(response.json())

        return response_410

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """One analytics table as CSV or XLSX from the signed download link the ads_analytics_export MCP tool
    returns (za-286).

     Auth model: no session and no bearer header (`security: []`) - the path `token` IS the credential, a
    signed single-use capability. The view enforces `ads.view` by proxy: the `ads_analytics_export` MCP
    tool checks `ads.view` on the caller's MCP grant, resolves the caller's organisations exactly as
    `GET /v1/ads/analytics/export` does (narrowed by `org_id` to that organisation and its clients) and
    stores them, with the filters, on a durable row (`AdsExportLink`, tenant-scoped by RLS). The link
    signs (HMAC, Django signing with its own salt) only that row's id, `table`, `file`, `by`, `locale`,
    the issuing MCP grant and its organisation, valid for 15 minutes, so its length does not grow with
    the number of organisations; every signed value must equal the row. The file is the same one
    `exportAdsAnalyticsTable` streams. Every unusable link - tampered, expired, the MCP grant that
    minted it revoked since or no longer covering every organisation on the link (its `ads.view` scope
    removed, or an organisation moved out of its subtree: the whole link is refused, never a smaller
    file; an organisation added since is never added to it), a grant on the platform agent's admin
    profile while the agent-access kill switch is off at download time (a link minted while it was on
    stops downloading the moment it is turned off; turned back on, an unused link inside its 15 minutes
    downloads again), an organisation no longer in good standing, or a table or filter that no longer
    parses - answers the same `404` (no oracle). A link is single-use: a second download answers `410`.
    Every answer, refusals included, carries `Cache-Control: no-store` and `Referrer-Policy: no-
    referrer`; the token is kept out of access logs, traces and the audit trail. Its own budget
    (`public_ads_analytics_export_link`, 120 per hour per address, fails closed).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """One analytics table as CSV or XLSX from the signed download link the ads_analytics_export MCP tool
    returns (za-286).

     Auth model: no session and no bearer header (`security: []`) - the path `token` IS the credential, a
    signed single-use capability. The view enforces `ads.view` by proxy: the `ads_analytics_export` MCP
    tool checks `ads.view` on the caller's MCP grant, resolves the caller's organisations exactly as
    `GET /v1/ads/analytics/export` does (narrowed by `org_id` to that organisation and its clients) and
    stores them, with the filters, on a durable row (`AdsExportLink`, tenant-scoped by RLS). The link
    signs (HMAC, Django signing with its own salt) only that row's id, `table`, `file`, `by`, `locale`,
    the issuing MCP grant and its organisation, valid for 15 minutes, so its length does not grow with
    the number of organisations; every signed value must equal the row. The file is the same one
    `exportAdsAnalyticsTable` streams. Every unusable link - tampered, expired, the MCP grant that
    minted it revoked since or no longer covering every organisation on the link (its `ads.view` scope
    removed, or an organisation moved out of its subtree: the whole link is refused, never a smaller
    file; an organisation added since is never added to it), a grant on the platform agent's admin
    profile while the agent-access kill switch is off at download time (a link minted while it was on
    stops downloading the moment it is turned off; turned back on, an unused link inside its 15 minutes
    downloads again), an organisation no longer in good standing, or a table or filter that no longer
    parses - answers the same `404` (no oracle). A link is single-use: a second download answers `410`.
    Every answer, refusals included, carries `Cache-Control: no-store` and `Referrer-Policy: no-
    referrer`; the token is kept out of access logs, traces and the audit trail. Its own budget
    (`public_ads_analytics_export_link`, 120 per hour per address, fails closed).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | str]:
    """One analytics table as CSV or XLSX from the signed download link the ads_analytics_export MCP tool
    returns (za-286).

     Auth model: no session and no bearer header (`security: []`) - the path `token` IS the credential, a
    signed single-use capability. The view enforces `ads.view` by proxy: the `ads_analytics_export` MCP
    tool checks `ads.view` on the caller's MCP grant, resolves the caller's organisations exactly as
    `GET /v1/ads/analytics/export` does (narrowed by `org_id` to that organisation and its clients) and
    stores them, with the filters, on a durable row (`AdsExportLink`, tenant-scoped by RLS). The link
    signs (HMAC, Django signing with its own salt) only that row's id, `table`, `file`, `by`, `locale`,
    the issuing MCP grant and its organisation, valid for 15 minutes, so its length does not grow with
    the number of organisations; every signed value must equal the row. The file is the same one
    `exportAdsAnalyticsTable` streams. Every unusable link - tampered, expired, the MCP grant that
    minted it revoked since or no longer covering every organisation on the link (its `ads.view` scope
    removed, or an organisation moved out of its subtree: the whole link is refused, never a smaller
    file; an organisation added since is never added to it), a grant on the platform agent's admin
    profile while the agent-access kill switch is off at download time (a link minted while it was on
    stops downloading the moment it is turned off; turned back on, an unused link inside its 15 minutes
    downloads again), an organisation no longer in good standing, or a table or filter that no longer
    parses - answers the same `404` (no oracle). A link is single-use: a second download answers `410`.
    Every answer, refusals included, carries `Cache-Control: no-store` and `Referrer-Policy: no-
    referrer`; the token is kept out of access logs, traces and the audit trail. Its own budget
    (`public_ads_analytics_export_link`, 120 per hour per address, fails closed).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | str | None:
    """One analytics table as CSV or XLSX from the signed download link the ads_analytics_export MCP tool
    returns (za-286).

     Auth model: no session and no bearer header (`security: []`) - the path `token` IS the credential, a
    signed single-use capability. The view enforces `ads.view` by proxy: the `ads_analytics_export` MCP
    tool checks `ads.view` on the caller's MCP grant, resolves the caller's organisations exactly as
    `GET /v1/ads/analytics/export` does (narrowed by `org_id` to that organisation and its clients) and
    stores them, with the filters, on a durable row (`AdsExportLink`, tenant-scoped by RLS). The link
    signs (HMAC, Django signing with its own salt) only that row's id, `table`, `file`, `by`, `locale`,
    the issuing MCP grant and its organisation, valid for 15 minutes, so its length does not grow with
    the number of organisations; every signed value must equal the row. The file is the same one
    `exportAdsAnalyticsTable` streams. Every unusable link - tampered, expired, the MCP grant that
    minted it revoked since or no longer covering every organisation on the link (its `ads.view` scope
    removed, or an organisation moved out of its subtree: the whole link is refused, never a smaller
    file; an organisation added since is never added to it), a grant on the platform agent's admin
    profile while the agent-access kill switch is off at download time (a link minted while it was on
    stops downloading the moment it is turned off; turned back on, an unused link inside its 15 minutes
    downloads again), an organisation no longer in good standing, or a table or filter that no longer
    parses - answers the same `404` (no oracle). A link is single-use: a second download answers `410`.
    Every answer, refusals included, carries `Cache-Control: no-store` and `Referrer-Policy: no-
    referrer`; the token is kept out of access logs, traces and the audit trail. Its own budget
    (`public_ads_analytics_export_link`, 120 per hour per address, fails closed).

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
