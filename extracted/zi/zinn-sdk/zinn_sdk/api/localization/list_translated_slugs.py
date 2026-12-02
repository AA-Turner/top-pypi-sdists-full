from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.translated_slugs import TranslatedSlugs
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    object_ref_prefix: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["object_ref_prefix"] = object_ref_prefix

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/i18n/slugs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TranslatedSlugs | None:
    if response.status_code == 200:
        response_200 = TranslatedSlugs.from_dict(response.json())

        return response_200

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
) -> Response[Error | TranslatedSlugs]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[Error | TranslatedSlugs]:
    """Get translated URL slugs for every locale.

     Returns the calling organization's translated public URL slugs, keyed by the canonical (source-
    locale) identifier then by locale — what the public frontend needs to build locale-routed URLs and
    `hreflang` alternates (CLAUDE.md §2.19, docs/28, docs/30).

    Reads the `slug` surface only.

    **Every emitted value is a valid URL path.** The stored translation is normalised on the way out —
    case-folded to lower case, inner whitespace and underscores collapsed to single hyphens, NFC — and a
    value that is still not a usable path after that (most often a model answer that lost one of the
    source's `/` separators, so it names a different route) is **omitted rather than emitted broken**.
    The caller then falls back to the canonical URL, which is a live, indexable page; publishing the
    broken form would advertise a URL the router cannot resolve.

    This was added by W24-B on 2026-08-20 (`docs/72` D12010) after measuring that **694 of 4,043**
    settled page slugs were values the public site's own validator refused — `"Über uns"`, `"Относно"` —
    every one `up_to_date`, every one counted complete on the admin Translation Status dashboard, and
    not one of them reachable by any reader in any language.

    **A locale's slug is emitted ONLY when its status is `up_to_date`.** This is stricter than `GET
    /v1/i18n/bundles/{locale}`, and deliberately so: a URL is not a string on a page, it is an identity.
    Publishing a slug that is still `stale`/`translating` means publishing a URL that will change again
    within minutes — every link, share and crawl against the interim URL then 404s or bounces through a
    redirect, which costs real link equity and manufactures redirect churn on exactly the pages SEO
    cares about. A locale whose slug is not yet settled is simply absent from the response, and the
    caller falls back to the canonical URL until it is.

    Args:
        object_ref_prefix (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslatedSlugs]
    """

    kwargs = _get_kwargs(
        object_ref_prefix=object_ref_prefix,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Error | TranslatedSlugs | None:
    """Get translated URL slugs for every locale.

     Returns the calling organization's translated public URL slugs, keyed by the canonical (source-
    locale) identifier then by locale — what the public frontend needs to build locale-routed URLs and
    `hreflang` alternates (CLAUDE.md §2.19, docs/28, docs/30).

    Reads the `slug` surface only.

    **Every emitted value is a valid URL path.** The stored translation is normalised on the way out —
    case-folded to lower case, inner whitespace and underscores collapsed to single hyphens, NFC — and a
    value that is still not a usable path after that (most often a model answer that lost one of the
    source's `/` separators, so it names a different route) is **omitted rather than emitted broken**.
    The caller then falls back to the canonical URL, which is a live, indexable page; publishing the
    broken form would advertise a URL the router cannot resolve.

    This was added by W24-B on 2026-08-20 (`docs/72` D12010) after measuring that **694 of 4,043**
    settled page slugs were values the public site's own validator refused — `"Über uns"`, `"Относно"` —
    every one `up_to_date`, every one counted complete on the admin Translation Status dashboard, and
    not one of them reachable by any reader in any language.

    **A locale's slug is emitted ONLY when its status is `up_to_date`.** This is stricter than `GET
    /v1/i18n/bundles/{locale}`, and deliberately so: a URL is not a string on a page, it is an identity.
    Publishing a slug that is still `stale`/`translating` means publishing a URL that will change again
    within minutes — every link, share and crawl against the interim URL then 404s or bounces through a
    redirect, which costs real link equity and manufactures redirect churn on exactly the pages SEO
    cares about. A locale whose slug is not yet settled is simply absent from the response, and the
    caller falls back to the canonical URL until it is.

    Args:
        object_ref_prefix (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslatedSlugs
    """

    return sync_detailed(
        client=client,
        object_ref_prefix=object_ref_prefix,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[Error | TranslatedSlugs]:
    """Get translated URL slugs for every locale.

     Returns the calling organization's translated public URL slugs, keyed by the canonical (source-
    locale) identifier then by locale — what the public frontend needs to build locale-routed URLs and
    `hreflang` alternates (CLAUDE.md §2.19, docs/28, docs/30).

    Reads the `slug` surface only.

    **Every emitted value is a valid URL path.** The stored translation is normalised on the way out —
    case-folded to lower case, inner whitespace and underscores collapsed to single hyphens, NFC — and a
    value that is still not a usable path after that (most often a model answer that lost one of the
    source's `/` separators, so it names a different route) is **omitted rather than emitted broken**.
    The caller then falls back to the canonical URL, which is a live, indexable page; publishing the
    broken form would advertise a URL the router cannot resolve.

    This was added by W24-B on 2026-08-20 (`docs/72` D12010) after measuring that **694 of 4,043**
    settled page slugs were values the public site's own validator refused — `"Über uns"`, `"Относно"` —
    every one `up_to_date`, every one counted complete on the admin Translation Status dashboard, and
    not one of them reachable by any reader in any language.

    **A locale's slug is emitted ONLY when its status is `up_to_date`.** This is stricter than `GET
    /v1/i18n/bundles/{locale}`, and deliberately so: a URL is not a string on a page, it is an identity.
    Publishing a slug that is still `stale`/`translating` means publishing a URL that will change again
    within minutes — every link, share and crawl against the interim URL then 404s or bounces through a
    redirect, which costs real link equity and manufactures redirect churn on exactly the pages SEO
    cares about. A locale whose slug is not yet settled is simply absent from the response, and the
    caller falls back to the canonical URL until it is.

    Args:
        object_ref_prefix (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TranslatedSlugs]
    """

    kwargs = _get_kwargs(
        object_ref_prefix=object_ref_prefix,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    object_ref_prefix: str | Unset = UNSET,
    limit: int | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Error | TranslatedSlugs | None:
    """Get translated URL slugs for every locale.

     Returns the calling organization's translated public URL slugs, keyed by the canonical (source-
    locale) identifier then by locale — what the public frontend needs to build locale-routed URLs and
    `hreflang` alternates (CLAUDE.md §2.19, docs/28, docs/30).

    Reads the `slug` surface only.

    **Every emitted value is a valid URL path.** The stored translation is normalised on the way out —
    case-folded to lower case, inner whitespace and underscores collapsed to single hyphens, NFC — and a
    value that is still not a usable path after that (most often a model answer that lost one of the
    source's `/` separators, so it names a different route) is **omitted rather than emitted broken**.
    The caller then falls back to the canonical URL, which is a live, indexable page; publishing the
    broken form would advertise a URL the router cannot resolve.

    This was added by W24-B on 2026-08-20 (`docs/72` D12010) after measuring that **694 of 4,043**
    settled page slugs were values the public site's own validator refused — `"Über uns"`, `"Относно"` —
    every one `up_to_date`, every one counted complete on the admin Translation Status dashboard, and
    not one of them reachable by any reader in any language.

    **A locale's slug is emitted ONLY when its status is `up_to_date`.** This is stricter than `GET
    /v1/i18n/bundles/{locale}`, and deliberately so: a URL is not a string on a page, it is an identity.
    Publishing a slug that is still `stale`/`translating` means publishing a URL that will change again
    within minutes — every link, share and crawl against the interim URL then 404s or bounces through a
    redirect, which costs real link equity and manufactures redirect churn on exactly the pages SEO
    cares about. A locale whose slug is not yet settled is simply absent from the response, and the
    caller falls back to the canonical URL until it is.

    Args:
        object_ref_prefix (str | Unset):
        limit (int | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TranslatedSlugs
    """

    return (
        await asyncio_detailed(
            client=client,
            object_ref_prefix=object_ref_prefix,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
