from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_message_catalogue import PublicMessageCatalogue
from ...types import UNSET, Response, Unset


def _get_kwargs(
    locale: str,
    *,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_build_token, Unset):
        headers["X-Zinn-Build-Token"] = str(x_zinn_build_token)

    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/i18n/catalogues/{locale}".format(
            locale=quote(str(locale), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | PublicMessageCatalogue | None:
    if response.status_code == 200:
        response_200 = PublicMessageCatalogue.from_dict(response.json())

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
) -> Response[Any | Error | PublicMessageCatalogue]:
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
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicMessageCatalogue]:
    """Get the public site's UI message catalogue for one locale.

     Returns the Zinn® marketing site's own UI strings for `locale`, **nested** in the shape `next-intl`
    consumes directly — the read `marketplace-web` performs on the server at render time.

    **Public, and non-tenant.** Unlike `getTranslationBundle` this needs no credential and has no
    organization scope: it returns the platform's own strings, which are already present in the public
    HTML of every page in that language. That is also what makes it cacheable by URL at the edge — an
    `Authorization` header suppresses shared caching, which would put a network round trip on every page
    render.

    **Why it exists next to `getTranslationBundle`.** The bundle is the *build-time* read:
    authenticated, tenant-scoped, and shaped as `object_ref → field → {text, status}` for a script that
    re-nests it and commits `messages/<locale>.json`. That made a finished translation wait for a
    commit, a rebuild and a deploy. This is the *render-time* read, so a finished translation goes live
    on its own.

    **`up_to_date` only** — deliberately stricter than the bundle's last-good-while-stale rule. The site
    layers this response *over* its committed catalogue, so an omitted key falls back to the committed
    translation rather than to English; serving stale text here could only replace a good translation
    with an older one.

    **An unknown-to-the-pipeline locale is a `200` with an empty `messages` object, never a `404`.** The
    caller treats any failure as "use the committed catalogue", so a `404` would be indistinguishable
    from an outage and would report a locale that simply has not been translated yet as the engine being
    broken.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.
    Send `If-None-Match` for a `304`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicMessageCatalogue]
    """

    kwargs = _get_kwargs(
        locale=locale,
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
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicMessageCatalogue | None:
    """Get the public site's UI message catalogue for one locale.

     Returns the Zinn® marketing site's own UI strings for `locale`, **nested** in the shape `next-intl`
    consumes directly — the read `marketplace-web` performs on the server at render time.

    **Public, and non-tenant.** Unlike `getTranslationBundle` this needs no credential and has no
    organization scope: it returns the platform's own strings, which are already present in the public
    HTML of every page in that language. That is also what makes it cacheable by URL at the edge — an
    `Authorization` header suppresses shared caching, which would put a network round trip on every page
    render.

    **Why it exists next to `getTranslationBundle`.** The bundle is the *build-time* read:
    authenticated, tenant-scoped, and shaped as `object_ref → field → {text, status}` for a script that
    re-nests it and commits `messages/<locale>.json`. That made a finished translation wait for a
    commit, a rebuild and a deploy. This is the *render-time* read, so a finished translation goes live
    on its own.

    **`up_to_date` only** — deliberately stricter than the bundle's last-good-while-stale rule. The site
    layers this response *over* its committed catalogue, so an omitted key falls back to the committed
    translation rather than to English; serving stale text here could only replace a good translation
    with an older one.

    **An unknown-to-the-pipeline locale is a `200` with an empty `messages` object, never a `404`.** The
    caller treats any failure as "use the committed catalogue", so a `404` would be indistinguishable
    from an outage and would report a locale that simply has not been translated yet as the engine being
    broken.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.
    Send `If-None-Match` for a `304`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicMessageCatalogue
    """

    return sync_detailed(
        locale=locale,
        client=client,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicMessageCatalogue]:
    """Get the public site's UI message catalogue for one locale.

     Returns the Zinn® marketing site's own UI strings for `locale`, **nested** in the shape `next-intl`
    consumes directly — the read `marketplace-web` performs on the server at render time.

    **Public, and non-tenant.** Unlike `getTranslationBundle` this needs no credential and has no
    organization scope: it returns the platform's own strings, which are already present in the public
    HTML of every page in that language. That is also what makes it cacheable by URL at the edge — an
    `Authorization` header suppresses shared caching, which would put a network round trip on every page
    render.

    **Why it exists next to `getTranslationBundle`.** The bundle is the *build-time* read:
    authenticated, tenant-scoped, and shaped as `object_ref → field → {text, status}` for a script that
    re-nests it and commits `messages/<locale>.json`. That made a finished translation wait for a
    commit, a rebuild and a deploy. This is the *render-time* read, so a finished translation goes live
    on its own.

    **`up_to_date` only** — deliberately stricter than the bundle's last-good-while-stale rule. The site
    layers this response *over* its committed catalogue, so an omitted key falls back to the committed
    translation rather than to English; serving stale text here could only replace a good translation
    with an older one.

    **An unknown-to-the-pipeline locale is a `200` with an empty `messages` object, never a `404`.** The
    caller treats any failure as "use the committed catalogue", so a `404` would be indistinguishable
    from an outage and would report a locale that simply has not been translated yet as the engine being
    broken.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.
    Send `If-None-Match` for a `304`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicMessageCatalogue]
    """

    kwargs = _get_kwargs(
        locale=locale,
        x_zinn_build_token=x_zinn_build_token,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    x_zinn_build_token: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicMessageCatalogue | None:
    """Get the public site's UI message catalogue for one locale.

     Returns the Zinn® marketing site's own UI strings for `locale`, **nested** in the shape `next-intl`
    consumes directly — the read `marketplace-web` performs on the server at render time.

    **Public, and non-tenant.** Unlike `getTranslationBundle` this needs no credential and has no
    organization scope: it returns the platform's own strings, which are already present in the public
    HTML of every page in that language. That is also what makes it cacheable by URL at the edge — an
    `Authorization` header suppresses shared caching, which would put a network round trip on every page
    render.

    **Why it exists next to `getTranslationBundle`.** The bundle is the *build-time* read:
    authenticated, tenant-scoped, and shaped as `object_ref → field → {text, status}` for a script that
    re-nests it and commits `messages/<locale>.json`. That made a finished translation wait for a
    commit, a rebuild and a deploy. This is the *render-time* read, so a finished translation goes live
    on its own.

    **`up_to_date` only** — deliberately stricter than the bundle's last-good-while-stale rule. The site
    layers this response *over* its committed catalogue, so an omitted key falls back to the committed
    translation rather than to English; serving stale text here could only replace a good translation
    with an older one.

    **An unknown-to-the-pipeline locale is a `200` with an empty `messages` object, never a `404`.** The
    caller treats any failure as "use the committed catalogue", so a `404` would be indistinguishable
    from an outage and would report a locale that simply has not been translated yet as the engine being
    broken.

    Cacheable: strong `ETag` plus `Cache-Control: public, max-age=300, stale-while-revalidate=86400`.
    Send `If-None-Match` for a `304`.

    Args:
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        x_zinn_build_token (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicMessageCatalogue
    """

    return (
        await asyncio_detailed(
            locale=locale,
            client=client,
            x_zinn_build_token=x_zinn_build_token,
            if_none_match=if_none_match,
        )
    ).parsed
