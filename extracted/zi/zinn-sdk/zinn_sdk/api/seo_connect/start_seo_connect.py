from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_connect_device_code import SeoConnectDeviceCode
from ...models.seo_connect_start_input import SeoConnectStartInput
from ...types import Response


def _get_kwargs(
    *,
    body: SeoConnectStartInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-connect/start",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoConnectDeviceCode | None:
    if response.status_code == 201:
        response_201 = SeoConnectDeviceCode.from_dict(response.json())

        return response_201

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
) -> Response[Error | SeoConnectDeviceCode]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectStartInput,
) -> Response[Error | SeoConnectDeviceCode]:
    """Start connecting a Zinn® SEO site to a Zinn® account (device code).

     Called server-side by the Zinn® SEO WordPress plugin after the site owner agreed on its opt-in
    screen (WordPress.org guideline 7). Returns a secret `device_code` the site keeps and a short
    `user_code` (`BCDF-GHJK`) with the page the plugin opens in a NEW TAB, where a signed-in member
    approves the site for one organization (`approveSeoConnect`). The site then polls
    `exchangeSeoConnect`. Requests last ten minutes. No password ever enters wp-admin. ADR 0038.

    **Anonymous**, server-to-server (no CORS). Budget: 120/hour per IP, sized for shared hosting where
    many sites share one address; `429` with `Retry-After`.

    Args:
        body (SeoConnectStartInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoConnectDeviceCode]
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
    body: SeoConnectStartInput,
) -> Error | SeoConnectDeviceCode | None:
    """Start connecting a Zinn® SEO site to a Zinn® account (device code).

     Called server-side by the Zinn® SEO WordPress plugin after the site owner agreed on its opt-in
    screen (WordPress.org guideline 7). Returns a secret `device_code` the site keeps and a short
    `user_code` (`BCDF-GHJK`) with the page the plugin opens in a NEW TAB, where a signed-in member
    approves the site for one organization (`approveSeoConnect`). The site then polls
    `exchangeSeoConnect`. Requests last ten minutes. No password ever enters wp-admin. ADR 0038.

    **Anonymous**, server-to-server (no CORS). Budget: 120/hour per IP, sized for shared hosting where
    many sites share one address; `429` with `Retry-After`.

    Args:
        body (SeoConnectStartInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoConnectDeviceCode
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectStartInput,
) -> Response[Error | SeoConnectDeviceCode]:
    """Start connecting a Zinn® SEO site to a Zinn® account (device code).

     Called server-side by the Zinn® SEO WordPress plugin after the site owner agreed on its opt-in
    screen (WordPress.org guideline 7). Returns a secret `device_code` the site keeps and a short
    `user_code` (`BCDF-GHJK`) with the page the plugin opens in a NEW TAB, where a signed-in member
    approves the site for one organization (`approveSeoConnect`). The site then polls
    `exchangeSeoConnect`. Requests last ten minutes. No password ever enters wp-admin. ADR 0038.

    **Anonymous**, server-to-server (no CORS). Budget: 120/hour per IP, sized for shared hosting where
    many sites share one address; `429` with `Retry-After`.

    Args:
        body (SeoConnectStartInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoConnectDeviceCode]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SeoConnectStartInput,
) -> Error | SeoConnectDeviceCode | None:
    """Start connecting a Zinn® SEO site to a Zinn® account (device code).

     Called server-side by the Zinn® SEO WordPress plugin after the site owner agreed on its opt-in
    screen (WordPress.org guideline 7). Returns a secret `device_code` the site keeps and a short
    `user_code` (`BCDF-GHJK`) with the page the plugin opens in a NEW TAB, where a signed-in member
    approves the site for one organization (`approveSeoConnect`). The site then polls
    `exchangeSeoConnect`. Requests last ten minutes. No password ever enters wp-admin. ADR 0038.

    **Anonymous**, server-to-server (no CORS). Budget: 120/hour per IP, sized for shared hosting where
    many sites share one address; `429` with `Retry-After`.

    Args:
        body (SeoConnectStartInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoConnectDeviceCode
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
