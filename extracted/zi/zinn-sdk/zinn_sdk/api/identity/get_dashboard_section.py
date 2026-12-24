from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dashboard_section import DashboardSection
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/me/dashboard-section",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DashboardSection | Error | None:
    if response.status_code == 200:
        response_200 = DashboardSection.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DashboardSection | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DashboardSection | Error]:
    """The dashboard product section this person last worked in.

     The dashboard is split into product sections (Hosting & cloud, Zinn® Deploy, SEO Autopilot, SEO and
    AI visibility, Zinn® Campaigns, Zinn® Ads, Zinn® Agents, Zinn® Boards, Marketplace, Partners). The
    section is held on the PERSON so the next sign-in opens it on every device and in the phone app.
    `section` is null when nobody has chosen yet (the client falls back to the sign-up product, then
    Hosting), and also when a stored id was retired by a later release.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DashboardSection | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> DashboardSection | Error | None:
    """The dashboard product section this person last worked in.

     The dashboard is split into product sections (Hosting & cloud, Zinn® Deploy, SEO Autopilot, SEO and
    AI visibility, Zinn® Campaigns, Zinn® Ads, Zinn® Agents, Zinn® Boards, Marketplace, Partners). The
    section is held on the PERSON so the next sign-in opens it on every device and in the phone app.
    `section` is null when nobody has chosen yet (the client falls back to the sign-up product, then
    Hosting), and also when a stored id was retired by a later release.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DashboardSection | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[DashboardSection | Error]:
    """The dashboard product section this person last worked in.

     The dashboard is split into product sections (Hosting & cloud, Zinn® Deploy, SEO Autopilot, SEO and
    AI visibility, Zinn® Campaigns, Zinn® Ads, Zinn® Agents, Zinn® Boards, Marketplace, Partners). The
    section is held on the PERSON so the next sign-in opens it on every device and in the phone app.
    `section` is null when nobody has chosen yet (the client falls back to the sign-up product, then
    Hosting), and also when a stored id was retired by a later release.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DashboardSection | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> DashboardSection | Error | None:
    """The dashboard product section this person last worked in.

     The dashboard is split into product sections (Hosting & cloud, Zinn® Deploy, SEO Autopilot, SEO and
    AI visibility, Zinn® Campaigns, Zinn® Ads, Zinn® Agents, Zinn® Boards, Marketplace, Partners). The
    section is held on the PERSON so the next sign-in opens it on every device and in the phone app.
    `section` is null when nobody has chosen yet (the client falls back to the sign-up product, then
    Hosting), and also when a stored id was retired by a later release.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DashboardSection | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
