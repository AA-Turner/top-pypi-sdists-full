from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_translation_bundle import SiteTranslationBundle
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    locale: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/translation/bundle/{locale}".format(
            site_id=quote(str(site_id), safe=""),
            locale=quote(str(locale), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslationBundle | None:
    if response.status_code == 200:
        response_200 = SiteTranslationBundle.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTranslationBundle]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTranslationBundle]:
    """One locale of a site's translated content, for the site itself to render.

     Every translated string this site has in `locale`, keyed by document. **This is the consumer end of
    the product**: the Zinn® Translate plugin on the customer's own WordPress site calls it, caches the
    payload, and swaps titles, bodies, excerpts and slugs at render time.

    **Last-good-while-stale, per string.** An entry is returned whenever its text is non-empty, whatever
    its status: a re-translation in flight must not blank a paragraph that is already live on someone's
    site. A string with no translation yet is **absent from the payload** rather than present and empty
    — the plugin then renders the customer's own words, and those two cases mean different things.

    Readable without good standing, deliberately: taking a live site's translated pages down over an
    unpaid invoice is a worse outcome than the invoice, and the customer never agreed to it. It does
    require a live subscription — a site that never bought this gets a `403`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationBundle]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTranslationBundle | None:
    """One locale of a site's translated content, for the site itself to render.

     Every translated string this site has in `locale`, keyed by document. **This is the consumer end of
    the product**: the Zinn® Translate plugin on the customer's own WordPress site calls it, caches the
    payload, and swaps titles, bodies, excerpts and slugs at render time.

    **Last-good-while-stale, per string.** An entry is returned whenever its text is non-empty, whatever
    its status: a re-translation in flight must not blank a paragraph that is already live on someone's
    site. A string with no translation yet is **absent from the payload** rather than present and empty
    — the plugin then renders the customer's own words, and those two cases mean different things.

    Readable without good standing, deliberately: taking a live site's translated pages down over an
    unpaid invoice is a worse outcome than the invoice, and the customer never agreed to it. It does
    require a live subscription — a site that never bought this gets a `403`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationBundle
    """

    return sync_detailed(
        site_id=site_id,
        locale=locale,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTranslationBundle]:
    """One locale of a site's translated content, for the site itself to render.

     Every translated string this site has in `locale`, keyed by document. **This is the consumer end of
    the product**: the Zinn® Translate plugin on the customer's own WordPress site calls it, caches the
    payload, and swaps titles, bodies, excerpts and slugs at render time.

    **Last-good-while-stale, per string.** An entry is returned whenever its text is non-empty, whatever
    its status: a re-translation in flight must not blank a paragraph that is already live on someone's
    site. A string with no translation yet is **absent from the payload** rather than present and empty
    — the plugin then renders the customer's own words, and those two cases mean different things.

    Readable without good standing, deliberately: taking a live site's translated pages down over an
    unpaid invoice is a worse outcome than the invoice, and the customer never agreed to it. It does
    require a live subscription — a site that never bought this gets a `403`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslationBundle]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTranslationBundle | None:
    """One locale of a site's translated content, for the site itself to render.

     Every translated string this site has in `locale`, keyed by document. **This is the consumer end of
    the product**: the Zinn® Translate plugin on the customer's own WordPress site calls it, caches the
    payload, and swaps titles, bodies, excerpts and slugs at render time.

    **Last-good-while-stale, per string.** An entry is returned whenever its text is non-empty, whatever
    its status: a re-translation in flight must not blank a paragraph that is already live on someone's
    site. A string with no translation yet is **absent from the payload** rather than present and empty
    — the plugin then renders the customer's own words, and those two cases mean different things.

    Readable without good standing, deliberately: taking a live site's translated pages down over an
    unpaid invoice is a worse outcome than the invoice, and the customer never agreed to it. It does
    require a live subscription — a site that never bought this gets a `403`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslationBundle
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            locale=locale,
            client=client,
        )
    ).parsed
