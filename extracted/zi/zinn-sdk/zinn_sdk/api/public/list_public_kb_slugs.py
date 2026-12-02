from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.kb_slug_map_list import KbSlugMapList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/kb/slugs",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | KbSlugMapList | None:
    if response.status_code == 200:
        response_200 = KbSlugMapList.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | KbSlugMapList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | KbSlugMapList]:
    """Every published article's URL segment, in every locale.

     Anonymous. ⛔ Written for the public site's SITEMAP builder, which has to emit 58 localized sitemaps
    and until 2026-08-22 emitted the English article slug in all of them — so `/de/wissensdatenbank/why-
    a-listing-hides-…` and `/de/wissensdatenbank/warum-ein-inserat-…` both answered `200`, each claiming
    to be canonical, at 57 locales × every article. ⛔ ONE request for all locales, never one per locale:
    a per-locale read gave `/sitemaps/so.xml` an 18.64 s TTFB and made every edge purge a 58-way herd
    against the engine (#3059, #3111, #3154). ⭐ English is included explicitly in `locales` so a caller
    never rewrites the fallback.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbSlugMapList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | KbSlugMapList | None:
    """Every published article's URL segment, in every locale.

     Anonymous. ⛔ Written for the public site's SITEMAP builder, which has to emit 58 localized sitemaps
    and until 2026-08-22 emitted the English article slug in all of them — so `/de/wissensdatenbank/why-
    a-listing-hides-…` and `/de/wissensdatenbank/warum-ein-inserat-…` both answered `200`, each claiming
    to be canonical, at 57 locales × every article. ⛔ ONE request for all locales, never one per locale:
    a per-locale read gave `/sitemaps/so.xml` an 18.64 s TTFB and made every edge purge a 58-way herd
    against the engine (#3059, #3111, #3154). ⭐ English is included explicitly in `locales` so a caller
    never rewrites the fallback.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbSlugMapList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | KbSlugMapList]:
    """Every published article's URL segment, in every locale.

     Anonymous. ⛔ Written for the public site's SITEMAP builder, which has to emit 58 localized sitemaps
    and until 2026-08-22 emitted the English article slug in all of them — so `/de/wissensdatenbank/why-
    a-listing-hides-…` and `/de/wissensdatenbank/warum-ein-inserat-…` both answered `200`, each claiming
    to be canonical, at 57 locales × every article. ⛔ ONE request for all locales, never one per locale:
    a per-locale read gave `/sitemaps/so.xml` an 18.64 s TTFB and made every edge purge a 58-way herd
    against the engine (#3059, #3111, #3154). ⭐ English is included explicitly in `locales` so a caller
    never rewrites the fallback.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | KbSlugMapList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | KbSlugMapList | None:
    """Every published article's URL segment, in every locale.

     Anonymous. ⛔ Written for the public site's SITEMAP builder, which has to emit 58 localized sitemaps
    and until 2026-08-22 emitted the English article slug in all of them — so `/de/wissensdatenbank/why-
    a-listing-hides-…` and `/de/wissensdatenbank/warum-ein-inserat-…` both answered `200`, each claiming
    to be canonical, at 57 locales × every article. ⛔ ONE request for all locales, never one per locale:
    a per-locale read gave `/sitemaps/so.xml` an 18.64 s TTFB and made every edge purge a 58-way herd
    against the engine (#3059, #3111, #3154). ⭐ English is included explicitly in `locales` so a caller
    never rewrites the fallback.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | KbSlugMapList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
