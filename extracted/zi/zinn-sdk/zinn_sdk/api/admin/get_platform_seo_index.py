from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_seo_index import PlatformSeoIndex
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/seo/index",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformSeoIndex | None:
    if response.status_code == 200:
        response_200 = PlatformSeoIndex.from_dict(response.json())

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
) -> Response[Error | PlatformSeoIndex]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PlatformSeoIndex]:
    """Our own site's search-index status, locale by locale.

     **Staff only** (`platform.seo.manage`). The cached search-index reading for zinndigital.com and each
    of its 58 locales.

    Search Console reports *which reasons* pages are not indexed; it never reports *which locales*. A
    per-locale `site:` prefix query answers that, and the two figures are not comparable: `site:`
    returns a loose upper bound (measured 3,020 for the whole site against Search Console's 462 for the
    same property on the same day). Use these numbers to compare locales with each other and with
    themselves over time — never as a page census.

    `state` carries four values and `unknown` is **not** `not_indexed`: the first means our provider
    could not answer, the second means the search engine answered and has nothing. This endpoint never
    calls the provider, so it is free to render.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformSeoIndex]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PlatformSeoIndex | None:
    """Our own site's search-index status, locale by locale.

     **Staff only** (`platform.seo.manage`). The cached search-index reading for zinndigital.com and each
    of its 58 locales.

    Search Console reports *which reasons* pages are not indexed; it never reports *which locales*. A
    per-locale `site:` prefix query answers that, and the two figures are not comparable: `site:`
    returns a loose upper bound (measured 3,020 for the whole site against Search Console's 462 for the
    same property on the same day). Use these numbers to compare locales with each other and with
    themselves over time — never as a page census.

    `state` carries four values and `unknown` is **not** `not_indexed`: the first means our provider
    could not answer, the second means the search engine answered and has nothing. This endpoint never
    calls the provider, so it is free to render.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformSeoIndex
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PlatformSeoIndex]:
    """Our own site's search-index status, locale by locale.

     **Staff only** (`platform.seo.manage`). The cached search-index reading for zinndigital.com and each
    of its 58 locales.

    Search Console reports *which reasons* pages are not indexed; it never reports *which locales*. A
    per-locale `site:` prefix query answers that, and the two figures are not comparable: `site:`
    returns a loose upper bound (measured 3,020 for the whole site against Search Console's 462 for the
    same property on the same day). Use these numbers to compare locales with each other and with
    themselves over time — never as a page census.

    `state` carries four values and `unknown` is **not** `not_indexed`: the first means our provider
    could not answer, the second means the search engine answered and has nothing. This endpoint never
    calls the provider, so it is free to render.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformSeoIndex]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PlatformSeoIndex | None:
    """Our own site's search-index status, locale by locale.

     **Staff only** (`platform.seo.manage`). The cached search-index reading for zinndigital.com and each
    of its 58 locales.

    Search Console reports *which reasons* pages are not indexed; it never reports *which locales*. A
    per-locale `site:` prefix query answers that, and the two figures are not comparable: `site:`
    returns a loose upper bound (measured 3,020 for the whole site against Search Console's 462 for the
    same property on the same day). Use these numbers to compare locales with each other and with
    themselves over time — never as a page census.

    `state` carries four values and `unknown` is **not** `not_indexed`: the first means our provider
    could not answer, the second means the search engine answered and has nothing. This endpoint never
    calls the provider, so it is free to render.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformSeoIndex
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
