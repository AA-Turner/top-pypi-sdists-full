from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_document_translations import PublicDocumentTranslations
from ...types import UNSET, Response, Unset


def _get_kwargs(
    locale: str,
    *,
    object_ref: str,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_build_token, Unset):
        headers["X-Zinn-Build-Token"] = str(x_zinn_build_token)

    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["object_ref"] = object_ref

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/i18n/documents/{locale}".format(
            locale=quote(str(locale), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | PublicDocumentTranslations | None:
    if response.status_code == 200:
        response_200 = PublicDocumentTranslations.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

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
) -> Response[Any | Error | PublicDocumentTranslations]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicDocumentTranslations]:
    """Get one marketing document's finished translations.

     Returns the finished translations for a **single** document, as `field -> text` across the surfaces
    a rendered page is built from (`page`, `meta_title`, `meta_description`, `alt_text`) — the read the
    public site performs on the server, per page, at render time.

    **Why a second public endpoint next to `getPublicMessageCatalogue`.** They are cached on different
    keys and answer different questions. The catalogue is one response per locale covering the shell
    (nav, footer, meta) and is read on every page; this is one response per document per locale, read
    only by the page it belongs to. Folding them together would churn the shell's cache entry whenever
    any of 60 marketing pages was retranslated.

    **⛔ `object_ref` is required.** One locale's whole `page` surface is ~7,879 entries — the read
    `scripts/i18n-pages.mjs` batches at build time, and the one that OOM-killed the engine on
    2026-08-05. Making the parameter optional would re-create that on a public, unauthenticated URL. A
    single document is ~131 leaves, which is what makes this safe on a render path behind an edge cache.

    **Public and non-tenant**, for the same reasons as the catalogue: the text is already in the page's
    HTML, and an `Authorization` header suppresses shared caching. **`up_to_date` only** — the site
    applies this *over* the document the current deploy already serves, so stale text could only replace
    a good translation with an older one.

    **An untranslated document is a `200` with an empty `fields` object, never a `404`** — the caller
    treats any failure as "use the build-time document", so a `404` would be indistinguishable from an
    outage.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (str):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicDocumentTranslations]
    """

    kwargs = _get_kwargs(
        locale=locale,
        object_ref=object_ref,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicDocumentTranslations | None:
    """Get one marketing document's finished translations.

     Returns the finished translations for a **single** document, as `field -> text` across the surfaces
    a rendered page is built from (`page`, `meta_title`, `meta_description`, `alt_text`) — the read the
    public site performs on the server, per page, at render time.

    **Why a second public endpoint next to `getPublicMessageCatalogue`.** They are cached on different
    keys and answer different questions. The catalogue is one response per locale covering the shell
    (nav, footer, meta) and is read on every page; this is one response per document per locale, read
    only by the page it belongs to. Folding them together would churn the shell's cache entry whenever
    any of 60 marketing pages was retranslated.

    **⛔ `object_ref` is required.** One locale's whole `page` surface is ~7,879 entries — the read
    `scripts/i18n-pages.mjs` batches at build time, and the one that OOM-killed the engine on
    2026-08-05. Making the parameter optional would re-create that on a public, unauthenticated URL. A
    single document is ~131 leaves, which is what makes this safe on a render path behind an edge cache.

    **Public and non-tenant**, for the same reasons as the catalogue: the text is already in the page's
    HTML, and an `Authorization` header suppresses shared caching. **`up_to_date` only** — the site
    applies this *over* the document the current deploy already serves, so stale text could only replace
    a good translation with an older one.

    **An untranslated document is a `200` with an empty `fields` object, never a `404`** — the caller
    treats any failure as "use the build-time document", so a `404` would be indistinguishable from an
    outage.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (str):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicDocumentTranslations
    """

    return sync_detailed(
        locale=locale,
        client=client,
        object_ref=object_ref,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicDocumentTranslations]:
    """Get one marketing document's finished translations.

     Returns the finished translations for a **single** document, as `field -> text` across the surfaces
    a rendered page is built from (`page`, `meta_title`, `meta_description`, `alt_text`) — the read the
    public site performs on the server, per page, at render time.

    **Why a second public endpoint next to `getPublicMessageCatalogue`.** They are cached on different
    keys and answer different questions. The catalogue is one response per locale covering the shell
    (nav, footer, meta) and is read on every page; this is one response per document per locale, read
    only by the page it belongs to. Folding them together would churn the shell's cache entry whenever
    any of 60 marketing pages was retranslated.

    **⛔ `object_ref` is required.** One locale's whole `page` surface is ~7,879 entries — the read
    `scripts/i18n-pages.mjs` batches at build time, and the one that OOM-killed the engine on
    2026-08-05. Making the parameter optional would re-create that on a public, unauthenticated URL. A
    single document is ~131 leaves, which is what makes this safe on a render path behind an edge cache.

    **Public and non-tenant**, for the same reasons as the catalogue: the text is already in the page's
    HTML, and an `Authorization` header suppresses shared caching. **`up_to_date` only** — the site
    applies this *over* the document the current deploy already serves, so stale text could only replace
    a good translation with an older one.

    **An untranslated document is a `200` with an empty `fields` object, never a `404`** — the caller
    treats any failure as "use the build-time document", so a `404` would be indistinguishable from an
    outage.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (str):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicDocumentTranslations]
    """

    kwargs = _get_kwargs(
        locale=locale,
        object_ref=object_ref,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    object_ref: str,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicDocumentTranslations | None:
    """Get one marketing document's finished translations.

     Returns the finished translations for a **single** document, as `field -> text` across the surfaces
    a rendered page is built from (`page`, `meta_title`, `meta_description`, `alt_text`) — the read the
    public site performs on the server, per page, at render time.

    **Why a second public endpoint next to `getPublicMessageCatalogue`.** They are cached on different
    keys and answer different questions. The catalogue is one response per locale covering the shell
    (nav, footer, meta) and is read on every page; this is one response per document per locale, read
    only by the page it belongs to. Folding them together would churn the shell's cache entry whenever
    any of 60 marketing pages was retranslated.

    **⛔ `object_ref` is required.** One locale's whole `page` surface is ~7,879 entries — the read
    `scripts/i18n-pages.mjs` batches at build time, and the one that OOM-killed the engine on
    2026-08-05. Making the parameter optional would re-create that on a public, unauthenticated URL. A
    single document is ~131 leaves, which is what makes this safe on a render path behind an edge cache.

    **Public and non-tenant**, for the same reasons as the catalogue: the text is already in the page's
    HTML, and an `Authorization` header suppresses shared caching. **`up_to_date` only** — the site
    applies this *over* the document the current deploy already serves, so stale text could only replace
    a good translation with an older one.

    **An untranslated document is a `200` with an empty `fields` object, never a `404`** — the caller
    treats any failure as "use the build-time document", so a `404` would be indistinguishable from an
    outage.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        object_ref (str):
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicDocumentTranslations
    """

    return (
        await asyncio_detailed(
            locale=locale,
            client=client,
            object_ref=object_ref,
            x_zinn_build_token=x_zinn_build_token,
            if_none_match=if_none_match,
        )
    ).parsed
