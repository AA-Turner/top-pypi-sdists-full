from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_edge import SeoEdge
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/edge",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoEdge | None:
    if response.status_code == 200:
        response_200 = SeoEdge.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoEdge]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoEdge]:
    """Whether the site is on Zinn® hosting, and what the engine does at its edge.

     On Zinn® hosting the plugin needs no Cloudflare connection: the engine purges the site's pages at
    its edge and makes the zone's AI-crawler setting follow the plugin's robots choice, on the account
    that serves the site. `ai_bots.why_not` says why the crawler switch is unavailable (`shared_zone`,
    `held`, `no_zone_control`, `unreadable`). Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoEdge]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SeoEdge | None:
    """Whether the site is on Zinn® hosting, and what the engine does at its edge.

     On Zinn® hosting the plugin needs no Cloudflare connection: the engine purges the site's pages at
    its edge and makes the zone's AI-crawler setting follow the plugin's robots choice, on the account
    that serves the site. `ai_bots.why_not` says why the crawler switch is unavailable (`shared_zone`,
    `held`, `no_zone_control`, `unreadable`). Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoEdge
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoEdge]:
    """Whether the site is on Zinn® hosting, and what the engine does at its edge.

     On Zinn® hosting the plugin needs no Cloudflare connection: the engine purges the site's pages at
    its edge and makes the zone's AI-crawler setting follow the plugin's robots choice, on the account
    that serves the site. `ai_bots.why_not` says why the crawler switch is unavailable (`shared_zone`,
    `held`, `no_zone_control`, `unreadable`). Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoEdge]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SeoEdge | None:
    """Whether the site is on Zinn® hosting, and what the engine does at its edge.

     On Zinn® hosting the plugin needs no Cloudflare connection: the engine purges the site's pages at
    its edge and makes the zone's AI-crawler setting follow the plugin's robots choice, on the account
    that serves the site. `ai_bots.why_not` says why the crawler switch is unavailable (`shared_zone`,
    `held`, `no_zone_control`, `unreadable`). Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoEdge
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
