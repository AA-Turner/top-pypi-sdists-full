from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_click import PluginClick
from ...types import Response


def _get_kwargs(
    *,
    body: PluginClick,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/plugin-clicks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginClick,
) -> Response[Any | Error]:
    """A visitor on one of our sites clicked a plugin-store checkout or a free download.

     docs/1002 §4 — the beacon our product sites send (`navigator.sendBeacon`, so the body may arrive as
    `text/plain`; it is read as JSON either way, at most 8 KiB). The engine records the click so the
    store's sale, which happens on a checkout we cannot tag, can be joined back to the advert and site
    that produced it. Kept: the store product and plan named by `href` (a store checkout, a free
    download on wordpress.org, GitHub or our own `api.zinndigital.com/v1/plugins/<slug>/download`), the
    site (from `Origin`), the ad networks' click ids (Google's, `msclkid`, `twclid` and ChatGPT Ads'
    `oppref`), UTM source/medium/campaign, the landing page (host + path, never a query) and GA4's own
    client/session id. ⛔ The visitor's IP is kept ONLY as a keyed hash, and only when the engine can
    establish the real client address. Always answers `204` with no body, whether or not anything was
    recorded. Anonymous; throttled per source address (`plugin_click`).

    Args:
        body (PluginClick): docs/1002 §4 — what the plugin sites' click beacon sends.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: PluginClick,
) -> Any | Error | None:
    """A visitor on one of our sites clicked a plugin-store checkout or a free download.

     docs/1002 §4 — the beacon our product sites send (`navigator.sendBeacon`, so the body may arrive as
    `text/plain`; it is read as JSON either way, at most 8 KiB). The engine records the click so the
    store's sale, which happens on a checkout we cannot tag, can be joined back to the advert and site
    that produced it. Kept: the store product and plan named by `href` (a store checkout, a free
    download on wordpress.org, GitHub or our own `api.zinndigital.com/v1/plugins/<slug>/download`), the
    site (from `Origin`), the ad networks' click ids (Google's, `msclkid`, `twclid` and ChatGPT Ads'
    `oppref`), UTM source/medium/campaign, the landing page (host + path, never a query) and GA4's own
    client/session id. ⛔ The visitor's IP is kept ONLY as a keyed hash, and only when the engine can
    establish the real client address. Always answers `204` with no body, whether or not anything was
    recorded. Anonymous; throttled per source address (`plugin_click`).

    Args:
        body (PluginClick): docs/1002 §4 — what the plugin sites' click beacon sends.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PluginClick,
) -> Response[Any | Error]:
    """A visitor on one of our sites clicked a plugin-store checkout or a free download.

     docs/1002 §4 — the beacon our product sites send (`navigator.sendBeacon`, so the body may arrive as
    `text/plain`; it is read as JSON either way, at most 8 KiB). The engine records the click so the
    store's sale, which happens on a checkout we cannot tag, can be joined back to the advert and site
    that produced it. Kept: the store product and plan named by `href` (a store checkout, a free
    download on wordpress.org, GitHub or our own `api.zinndigital.com/v1/plugins/<slug>/download`), the
    site (from `Origin`), the ad networks' click ids (Google's, `msclkid`, `twclid` and ChatGPT Ads'
    `oppref`), UTM source/medium/campaign, the landing page (host + path, never a query) and GA4's own
    client/session id. ⛔ The visitor's IP is kept ONLY as a keyed hash, and only when the engine can
    establish the real client address. Always answers `204` with no body, whether or not anything was
    recorded. Anonymous; throttled per source address (`plugin_click`).

    Args:
        body (PluginClick): docs/1002 §4 — what the plugin sites' click beacon sends.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PluginClick,
) -> Any | Error | None:
    """A visitor on one of our sites clicked a plugin-store checkout or a free download.

     docs/1002 §4 — the beacon our product sites send (`navigator.sendBeacon`, so the body may arrive as
    `text/plain`; it is read as JSON either way, at most 8 KiB). The engine records the click so the
    store's sale, which happens on a checkout we cannot tag, can be joined back to the advert and site
    that produced it. Kept: the store product and plan named by `href` (a store checkout, a free
    download on wordpress.org, GitHub or our own `api.zinndigital.com/v1/plugins/<slug>/download`), the
    site (from `Origin`), the ad networks' click ids (Google's, `msclkid`, `twclid` and ChatGPT Ads'
    `oppref`), UTM source/medium/campaign, the landing page (host + path, never a query) and GA4's own
    client/session id. ⛔ The visitor's IP is kept ONLY as a keyed hash, and only when the engine can
    establish the real client address. Always answers `204` with no body, whether or not anything was
    recorded. Anonymous; throttled per source address (`plugin_click`).

    Args:
        body (PluginClick): docs/1002 §4 — what the plugin sites' click beacon sends.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
