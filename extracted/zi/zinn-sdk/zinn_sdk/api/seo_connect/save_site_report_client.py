from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_report_client_input import SiteReportClientInput
from ...models.site_reports import SiteReports
from ...types import Response


def _get_kwargs(
    *,
    body: SiteReportClientInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/seo-connection/reports",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteReports | None:
    if response.status_code == 200:
        response_200 = SiteReports.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = SiteReports.from_dict(response.json())

        return response_201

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteReports]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: SiteReportClientInput,
) -> Response[Error | SiteReports]:
    """Set up or change this site's client and its report schedule.

     Zinn® SEO stage P12. The client's one domain is always the site's own host (a site never reports on
    another). Same rules and caps as `createClientReportClient`; refused past the plan's clients
    (`refusal.clientReports.notHeld` without Client Reports). Needs `seo.run`.

    Args:
        body (SiteReportClientInput): The site's client and schedule. ⛔ No `domains`: the site's
            own host is always the one domain.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteReports]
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
    client: AuthenticatedClient,
    body: SiteReportClientInput,
) -> Error | SiteReports | None:
    """Set up or change this site's client and its report schedule.

     Zinn® SEO stage P12. The client's one domain is always the site's own host (a site never reports on
    another). Same rules and caps as `createClientReportClient`; refused past the plan's clients
    (`refusal.clientReports.notHeld` without Client Reports). Needs `seo.run`.

    Args:
        body (SiteReportClientInput): The site's client and schedule. ⛔ No `domains`: the site's
            own host is always the one domain.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteReports
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: SiteReportClientInput,
) -> Response[Error | SiteReports]:
    """Set up or change this site's client and its report schedule.

     Zinn® SEO stage P12. The client's one domain is always the site's own host (a site never reports on
    another). Same rules and caps as `createClientReportClient`; refused past the plan's clients
    (`refusal.clientReports.notHeld` without Client Reports). Needs `seo.run`.

    Args:
        body (SiteReportClientInput): The site's client and schedule. ⛔ No `domains`: the site's
            own host is always the one domain.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteReports]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: SiteReportClientInput,
) -> Error | SiteReports | None:
    """Set up or change this site's client and its report schedule.

     Zinn® SEO stage P12. The client's one domain is always the site's own host (a site never reports on
    another). Same rules and caps as `createClientReportClient`; refused past the plan's clients
    (`refusal.clientReports.notHeld` without Client Reports). Needs `seo.run`.

    Args:
        body (SiteReportClientInput): The site's client and schedule. ⛔ No `domains`: the site's
            own host is always the one domain.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteReports
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
