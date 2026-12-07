from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.translation_bundle import TranslationBundle
from ...types import UNSET, Response, Unset


def _get_kwargs(
    locale: str,
    *,
    surface: str | Unset = UNSET,
    object_ref_prefix: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
    if_generation: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["surface"] = surface

    params["object_ref_prefix"] = object_ref_prefix

    params["object_ref"] = object_ref

    params["limit"] = limit

    params["cursor"] = cursor

    params["if_generation"] = if_generation

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/i18n/bundles/{locale}".format(
            locale=quote(str(locale), safe=""),
        ),
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | TranslationBundle | None:
    if response.status_code == 200:
        response_200 = TranslationBundle.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Any | Error | TranslationBundle]:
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
    surface: str | Unset = UNSET,
    object_ref_prefix: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
    if_generation: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | TranslationBundle]:
    """Get every translated string for one locale.

     Returns the calling organization's translated strings for `locale`, grouped by `object_ref` then
    `field` — the read a site build or an SSR render performs to populate a locale.

    **Last-good-while-stale.** An entry's `text` is returned whenever it is non-empty, *regardless of
    its `status`*: the store retains the previous translation while a re-translation is in flight, and
    serving that is better than serving an English string (or nothing) on a localized page. The per-
    entry `status` is exposed so the caller decides — a production build may accept `stale`, a release
    gate may refuse anything that is not `up_to_date`. Entries with no text yet are omitted entirely
    rather than returned blank.

    **Deliberately NOT cursor-paginated — a documented deviation from the rest of this API.** Every
    other collection here is cursor-paginated, and that is the right default for tenant data that grows
    without bound. This corpus is different: it is our own bounded, self-owned content, read as a single
    unit at build time. Paginating it would turn one build into hundreds of sequential round-trips *per
    locale* (58 locales × pages), for no isolation or performance benefit. Instead the response is
    bounded by a hard server-side cap; a bundle that would exceed it is a `422` naming the cap and
    telling the caller to narrow with `surface` or `object_ref_prefix` rather than silently truncating.

    Cacheable: responses carry a strong `ETag` over the bundle contents plus `Cache-Control: public,
    max-age=60`. Send `If-None-Match` to get a `304` and skip the transfer entirely.

    Rate limits: the per-principal `user` rate and the per-tenant `org` rate, except that an API key of
    the platform org itself (the public-site build) reads under its own `i18n_read_internal` bucket
    instead of `user`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry. Example: en.
        surface (str | Unset):
        object_ref_prefix (str | Unset):
        object_ref (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):
        if_generation (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | TranslationBundle]
    """

    kwargs = _get_kwargs(
        locale=locale,
        surface=surface,
        object_ref_prefix=object_ref_prefix,
        object_ref=object_ref,
        limit=limit,
        cursor=cursor,
        if_generation=if_generation,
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
    surface: str | Unset = UNSET,
    object_ref_prefix: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
    if_generation: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | TranslationBundle | None:
    """Get every translated string for one locale.

     Returns the calling organization's translated strings for `locale`, grouped by `object_ref` then
    `field` — the read a site build or an SSR render performs to populate a locale.

    **Last-good-while-stale.** An entry's `text` is returned whenever it is non-empty, *regardless of
    its `status`*: the store retains the previous translation while a re-translation is in flight, and
    serving that is better than serving an English string (or nothing) on a localized page. The per-
    entry `status` is exposed so the caller decides — a production build may accept `stale`, a release
    gate may refuse anything that is not `up_to_date`. Entries with no text yet are omitted entirely
    rather than returned blank.

    **Deliberately NOT cursor-paginated — a documented deviation from the rest of this API.** Every
    other collection here is cursor-paginated, and that is the right default for tenant data that grows
    without bound. This corpus is different: it is our own bounded, self-owned content, read as a single
    unit at build time. Paginating it would turn one build into hundreds of sequential round-trips *per
    locale* (58 locales × pages), for no isolation or performance benefit. Instead the response is
    bounded by a hard server-side cap; a bundle that would exceed it is a `422` naming the cap and
    telling the caller to narrow with `surface` or `object_ref_prefix` rather than silently truncating.

    Cacheable: responses carry a strong `ETag` over the bundle contents plus `Cache-Control: public,
    max-age=60`. Send `If-None-Match` to get a `304` and skip the transfer entirely.

    Rate limits: the per-principal `user` rate and the per-tenant `org` rate, except that an API key of
    the platform org itself (the public-site build) reads under its own `i18n_read_internal` bucket
    instead of `user`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry. Example: en.
        surface (str | Unset):
        object_ref_prefix (str | Unset):
        object_ref (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):
        if_generation (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | TranslationBundle
    """

    return sync_detailed(
        locale=locale,
        client=client,
        surface=surface,
        object_ref_prefix=object_ref_prefix,
        object_ref=object_ref,
        limit=limit,
        cursor=cursor,
        if_generation=if_generation,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    surface: str | Unset = UNSET,
    object_ref_prefix: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
    if_generation: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | TranslationBundle]:
    """Get every translated string for one locale.

     Returns the calling organization's translated strings for `locale`, grouped by `object_ref` then
    `field` — the read a site build or an SSR render performs to populate a locale.

    **Last-good-while-stale.** An entry's `text` is returned whenever it is non-empty, *regardless of
    its `status`*: the store retains the previous translation while a re-translation is in flight, and
    serving that is better than serving an English string (or nothing) on a localized page. The per-
    entry `status` is exposed so the caller decides — a production build may accept `stale`, a release
    gate may refuse anything that is not `up_to_date`. Entries with no text yet are omitted entirely
    rather than returned blank.

    **Deliberately NOT cursor-paginated — a documented deviation from the rest of this API.** Every
    other collection here is cursor-paginated, and that is the right default for tenant data that grows
    without bound. This corpus is different: it is our own bounded, self-owned content, read as a single
    unit at build time. Paginating it would turn one build into hundreds of sequential round-trips *per
    locale* (58 locales × pages), for no isolation or performance benefit. Instead the response is
    bounded by a hard server-side cap; a bundle that would exceed it is a `422` naming the cap and
    telling the caller to narrow with `surface` or `object_ref_prefix` rather than silently truncating.

    Cacheable: responses carry a strong `ETag` over the bundle contents plus `Cache-Control: public,
    max-age=60`. Send `If-None-Match` to get a `304` and skip the transfer entirely.

    Rate limits: the per-principal `user` rate and the per-tenant `org` rate, except that an API key of
    the platform org itself (the public-site build) reads under its own `i18n_read_internal` bucket
    instead of `user`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry. Example: en.
        surface (str | Unset):
        object_ref_prefix (str | Unset):
        object_ref (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):
        if_generation (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | TranslationBundle]
    """

    kwargs = _get_kwargs(
        locale=locale,
        surface=surface,
        object_ref_prefix=object_ref_prefix,
        object_ref=object_ref,
        limit=limit,
        cursor=cursor,
        if_generation=if_generation,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    surface: str | Unset = UNSET,
    object_ref_prefix: str | Unset = UNSET,
    object_ref: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
    if_generation: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | TranslationBundle | None:
    """Get every translated string for one locale.

     Returns the calling organization's translated strings for `locale`, grouped by `object_ref` then
    `field` — the read a site build or an SSR render performs to populate a locale.

    **Last-good-while-stale.** An entry's `text` is returned whenever it is non-empty, *regardless of
    its `status`*: the store retains the previous translation while a re-translation is in flight, and
    serving that is better than serving an English string (or nothing) on a localized page. The per-
    entry `status` is exposed so the caller decides — a production build may accept `stale`, a release
    gate may refuse anything that is not `up_to_date`. Entries with no text yet are omitted entirely
    rather than returned blank.

    **Deliberately NOT cursor-paginated — a documented deviation from the rest of this API.** Every
    other collection here is cursor-paginated, and that is the right default for tenant data that grows
    without bound. This corpus is different: it is our own bounded, self-owned content, read as a single
    unit at build time. Paginating it would turn one build into hundreds of sequential round-trips *per
    locale* (58 locales × pages), for no isolation or performance benefit. Instead the response is
    bounded by a hard server-side cap; a bundle that would exceed it is a `422` naming the cap and
    telling the caller to narrow with `surface` or `object_ref_prefix` rather than silently truncating.

    Cacheable: responses carry a strong `ETag` over the bundle contents plus `Cache-Control: public,
    max-age=60`. Send `If-None-Match` to get a `304` and skip the transfer entirely.

    Rate limits: the per-principal `user` rate and the per-tenant `org` rate, except that an API key of
    the platform org itself (the public-site build) reads under its own `i18n_read_internal` bucket
    instead of `user`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry. Example: en.
        surface (str | Unset):
        object_ref_prefix (str | Unset):
        object_ref (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):
        if_generation (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | TranslationBundle
    """

    return (
        await asyncio_detailed(
            locale=locale,
            client=client,
            surface=surface,
            object_ref_prefix=object_ref_prefix,
            object_ref=object_ref,
            limit=limit,
            cursor=cursor,
            if_generation=if_generation,
            if_none_match=if_none_match,
        )
    ).parsed
