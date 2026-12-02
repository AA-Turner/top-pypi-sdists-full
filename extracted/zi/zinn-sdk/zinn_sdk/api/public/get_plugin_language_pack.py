from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    slug: str,
    version: str,
    locale: str,
    *,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/plugins/{slug}/language-packs/{version}/{locale}".format(
            slug=quote(str(slug), safe=""),
            version=quote(str(version), safe=""),
            locale=quote(str(locale), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    slug: str,
    version: str,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error]:
    """One plugin version's translations for one language (a language pack).

     A zip of the plugin's catalogues for one locale: `<slug>-<locale>.mo` and the script catalogues
    `<slug>-<locale>-<md5>.json`, nothing else. A plugin built with `language_packs` (Zinn® SEO,
    Tranzly, Page Builder Sandwich) ships its source strings only, and its admin kit fetches the packs
    for the languages the site uses — the site's language and its users' — and installs them into `wp-
    content/languages/plugins/`.

    ⭐ Authenticated by the plugin, not by this channel: the zip carries `languages/language-packs.json`
    with the name, size and SHA-256 of every file of every pack, and a site installs a pack only when
    its files match exactly. `slug` is the plugin's text domain (its free slug; the Pro build uses the
    same packs).

    Public and unauthenticated: the caller is a WordPress site with no account of ours. A pack never
    changes once published and its URL carries the version, so it is cacheable for a year (`immutable`),
    and `If-None-Match` with its `ETag` (the quoted SHA-256) is answered `304` without the body.

    Rate-limited per caller address on its own bucket (`plugin_language_pack`, 3,000 a minute), not the
    catalogue's: every site on a shared host reaches us from one address and a site serving every
    language fetches one pack per language per plugin.

    Args:
        slug (str):
        version (str):
        locale (str):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        slug=slug,
        version=version,
        locale=locale,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: str,
    version: str,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | None:
    """One plugin version's translations for one language (a language pack).

     A zip of the plugin's catalogues for one locale: `<slug>-<locale>.mo` and the script catalogues
    `<slug>-<locale>-<md5>.json`, nothing else. A plugin built with `language_packs` (Zinn® SEO,
    Tranzly, Page Builder Sandwich) ships its source strings only, and its admin kit fetches the packs
    for the languages the site uses — the site's language and its users' — and installs them into `wp-
    content/languages/plugins/`.

    ⭐ Authenticated by the plugin, not by this channel: the zip carries `languages/language-packs.json`
    with the name, size and SHA-256 of every file of every pack, and a site installs a pack only when
    its files match exactly. `slug` is the plugin's text domain (its free slug; the Pro build uses the
    same packs).

    Public and unauthenticated: the caller is a WordPress site with no account of ours. A pack never
    changes once published and its URL carries the version, so it is cacheable for a year (`immutable`),
    and `If-None-Match` with its `ETag` (the quoted SHA-256) is answered `304` without the body.

    Rate-limited per caller address on its own bucket (`plugin_language_pack`, 3,000 a minute), not the
    catalogue's: every site on a shared host reaches us from one address and a site serving every
    language fetches one pack per language per plugin.

    Args:
        slug (str):
        version (str):
        locale (str):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        slug=slug,
        version=version,
        locale=locale,
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    slug: str,
    version: str,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error]:
    """One plugin version's translations for one language (a language pack).

     A zip of the plugin's catalogues for one locale: `<slug>-<locale>.mo` and the script catalogues
    `<slug>-<locale>-<md5>.json`, nothing else. A plugin built with `language_packs` (Zinn® SEO,
    Tranzly, Page Builder Sandwich) ships its source strings only, and its admin kit fetches the packs
    for the languages the site uses — the site's language and its users' — and installs them into `wp-
    content/languages/plugins/`.

    ⭐ Authenticated by the plugin, not by this channel: the zip carries `languages/language-packs.json`
    with the name, size and SHA-256 of every file of every pack, and a site installs a pack only when
    its files match exactly. `slug` is the plugin's text domain (its free slug; the Pro build uses the
    same packs).

    Public and unauthenticated: the caller is a WordPress site with no account of ours. A pack never
    changes once published and its URL carries the version, so it is cacheable for a year (`immutable`),
    and `If-None-Match` with its `ETag` (the quoted SHA-256) is answered `304` without the body.

    Rate-limited per caller address on its own bucket (`plugin_language_pack`, 3,000 a minute), not the
    catalogue's: every site on a shared host reaches us from one address and a site serving every
    language fetches one pack per language per plugin.

    Args:
        slug (str):
        version (str):
        locale (str):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        slug=slug,
        version=version,
        locale=locale,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: str,
    version: str,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | None:
    """One plugin version's translations for one language (a language pack).

     A zip of the plugin's catalogues for one locale: `<slug>-<locale>.mo` and the script catalogues
    `<slug>-<locale>-<md5>.json`, nothing else. A plugin built with `language_packs` (Zinn® SEO,
    Tranzly, Page Builder Sandwich) ships its source strings only, and its admin kit fetches the packs
    for the languages the site uses — the site's language and its users' — and installs them into `wp-
    content/languages/plugins/`.

    ⭐ Authenticated by the plugin, not by this channel: the zip carries `languages/language-packs.json`
    with the name, size and SHA-256 of every file of every pack, and a site installs a pack only when
    its files match exactly. `slug` is the plugin's text domain (its free slug; the Pro build uses the
    same packs).

    Public and unauthenticated: the caller is a WordPress site with no account of ours. A pack never
    changes once published and its URL carries the version, so it is cacheable for a year (`immutable`),
    and `If-None-Match` with its `ETag` (the quoted SHA-256) is answered `304` without the body.

    Rate-limited per caller address on its own bucket (`plugin_language_pack`, 3,000 a minute), not the
    catalogue's: every site on a shared host reaches us from one address and a site serving every
    language fetches one pack per language per plugin.

    Args:
        slug (str):
        version (str):
        locale (str):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            slug=slug,
            version=version,
            locale=locale,
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
