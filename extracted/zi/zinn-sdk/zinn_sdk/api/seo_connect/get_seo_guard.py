from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_guard import SeoGuard
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/guard",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoGuard | None:
    if response.status_code == 200:
        response_200 = SeoGuard.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoGuard]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoGuard]:
    """SEO Guard for this site — settings, open problems and recent fixes.

     SEO Guard checks the site from outside: the home page and up to 20 key pages for noindex (including
    WordPress's "Discourage search engines"), robots.txt blocking Google, the sitemap, canonical
    addresses changing together, the home title, the certificate's expiry and whether the site answers
    at all. Daily on Free, every 15 minutes on a Zinn® SEO Pro licence Freemius confirms. Created
    switched on at first use. Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGuard]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SeoGuard | None:
    """SEO Guard for this site — settings, open problems and recent fixes.

     SEO Guard checks the site from outside: the home page and up to 20 key pages for noindex (including
    WordPress's "Discourage search engines"), robots.txt blocking Google, the sitemap, canonical
    addresses changing together, the home title, the certificate's expiry and whether the site answers
    at all. Daily on Free, every 15 minutes on a Zinn® SEO Pro licence Freemius confirms. Created
    switched on at first use. Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGuard
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoGuard]:
    """SEO Guard for this site — settings, open problems and recent fixes.

     SEO Guard checks the site from outside: the home page and up to 20 key pages for noindex (including
    WordPress's "Discourage search engines"), robots.txt blocking Google, the sitemap, canonical
    addresses changing together, the home title, the certificate's expiry and whether the site answers
    at all. Daily on Free, every 15 minutes on a Zinn® SEO Pro licence Freemius confirms. Created
    switched on at first use. Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoGuard]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SeoGuard | None:
    """SEO Guard for this site — settings, open problems and recent fixes.

     SEO Guard checks the site from outside: the home page and up to 20 key pages for noindex (including
    WordPress's "Discourage search engines"), robots.txt blocking Google, the sitemap, canonical
    addresses changing together, the home title, the certificate's expiry and whether the site answers
    at all. Daily on Free, every 15 minutes on a Zinn® SEO Pro licence Freemius confirms. Created
    switched on at first use. Needs `seo.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoGuard
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
