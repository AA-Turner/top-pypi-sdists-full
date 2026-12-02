from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.marketplace_overview import MarketplaceOverview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    x_zinn_build_token: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_build_token, Unset):
        headers["X-Zinn-Build-Token"] = str(x_zinn_build_token)

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/overview",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> MarketplaceOverview | None:
    if response.status_code == 200:
        response_200 = MarketplaceOverview.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[MarketplaceOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    x_zinn_build_token: str | Unset = UNSET,
) -> Response[MarketplaceOverview]:
    """The marketplace hub — every vertical, the latest Zinn®s, what recently sold.

     docs/83 §6's hub, and the front door of the storefront. Anonymous, single-variant, no user-agent
    branch: these pages exist to rank, and a hub behind auth is a hub no crawler and no first-time
    visitor ever sees.

    Each vertical declares its own `storefront_layout`, which is what makes *"layouts suited to what is
    sold"* (owner, 2026-08-08) a row an operator can change rather than a map compiled into the frontend
    — a guest post renders as a comparison row, a website as a showcase, and the ninth marketplace is
    data entry rather than a deploy.

    ⛔ `recently_sold` respects the mask: a sold website's domain stays `site****.com` exactly as a live
    listing's does. Selling a site does not make its domain public.

    Args:
        locale (str | Unset):
        x_zinn_build_token (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MarketplaceOverview]
    """

    kwargs = _get_kwargs(
        locale=locale,
        x_zinn_build_token=x_zinn_build_token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    x_zinn_build_token: str | Unset = UNSET,
) -> MarketplaceOverview | None:
    """The marketplace hub — every vertical, the latest Zinn®s, what recently sold.

     docs/83 §6's hub, and the front door of the storefront. Anonymous, single-variant, no user-agent
    branch: these pages exist to rank, and a hub behind auth is a hub no crawler and no first-time
    visitor ever sees.

    Each vertical declares its own `storefront_layout`, which is what makes *"layouts suited to what is
    sold"* (owner, 2026-08-08) a row an operator can change rather than a map compiled into the frontend
    — a guest post renders as a comparison row, a website as a showcase, and the ninth marketplace is
    data entry rather than a deploy.

    ⛔ `recently_sold` respects the mask: a sold website's domain stays `site****.com` exactly as a live
    listing's does. Selling a site does not make its domain public.

    Args:
        locale (str | Unset):
        x_zinn_build_token (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        MarketplaceOverview
    """

    return sync_detailed(
        client=client,
        locale=locale,
        x_zinn_build_token=x_zinn_build_token,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    x_zinn_build_token: str | Unset = UNSET,
) -> Response[MarketplaceOverview]:
    """The marketplace hub — every vertical, the latest Zinn®s, what recently sold.

     docs/83 §6's hub, and the front door of the storefront. Anonymous, single-variant, no user-agent
    branch: these pages exist to rank, and a hub behind auth is a hub no crawler and no first-time
    visitor ever sees.

    Each vertical declares its own `storefront_layout`, which is what makes *"layouts suited to what is
    sold"* (owner, 2026-08-08) a row an operator can change rather than a map compiled into the frontend
    — a guest post renders as a comparison row, a website as a showcase, and the ninth marketplace is
    data entry rather than a deploy.

    ⛔ `recently_sold` respects the mask: a sold website's domain stays `site****.com` exactly as a live
    listing's does. Selling a site does not make its domain public.

    Args:
        locale (str | Unset):
        x_zinn_build_token (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MarketplaceOverview]
    """

    kwargs = _get_kwargs(
        locale=locale,
        x_zinn_build_token=x_zinn_build_token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    x_zinn_build_token: str | Unset = UNSET,
) -> MarketplaceOverview | None:
    """The marketplace hub — every vertical, the latest Zinn®s, what recently sold.

     docs/83 §6's hub, and the front door of the storefront. Anonymous, single-variant, no user-agent
    branch: these pages exist to rank, and a hub behind auth is a hub no crawler and no first-time
    visitor ever sees.

    Each vertical declares its own `storefront_layout`, which is what makes *"layouts suited to what is
    sold"* (owner, 2026-08-08) a row an operator can change rather than a map compiled into the frontend
    — a guest post renders as a comparison row, a website as a showcase, and the ninth marketplace is
    data entry rather than a deploy.

    ⛔ `recently_sold` respects the mask: a sold website's domain stays `site****.com` exactly as a live
    listing's does. Selling a site does not make its domain public.

    Args:
        locale (str | Unset):
        x_zinn_build_token (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        MarketplaceOverview
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            x_zinn_build_token=x_zinn_build_token,
        )
    ).parsed
