from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_translation import SiteTranslation
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/translation".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTranslation | None:
    if response.status_code == 200:
        response_200 = SiteTranslation.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTranslation]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTranslation]:
    """Whether this site is translated, and how far along it is.

     The state of Site Translation for one site: whether it is bought, which tier, how many words and
    documents we measured, when we last read the site, and per-locale progress.

    **A site with no subscription is a `200`, not a `404`.** The screen needs to render the offer, and
    "not bought" is an answer about a site that exists — returning `404` would make a site the customer
    owns look missing.

    `locales[]` reports every language with its own counts, and `served` says whether the customer has
    switched that language on for visitors. ⛔ `translated` and `served` are separate numbers on purpose:
    every tier translates every language, so a locale can be 100% translated and reach nobody because
    its owner has not enabled it. Merging them would report either a coverage figure nobody is served
    by, or a delivery figure that understates what is ready — the two mistakes `docs/28` was rewritten
    to stop making.

    Readable whether or not the account is in good standing: a customer behind on an invoice may still
    see what they have already paid for. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTranslation | None:
    """Whether this site is translated, and how far along it is.

     The state of Site Translation for one site: whether it is bought, which tier, how many words and
    documents we measured, when we last read the site, and per-locale progress.

    **A site with no subscription is a `200`, not a `404`.** The screen needs to render the offer, and
    "not bought" is an answer about a site that exists — returning `404` would make a site the customer
    owns look missing.

    `locales[]` reports every language with its own counts, and `served` says whether the customer has
    switched that language on for visitors. ⛔ `translated` and `served` are separate numbers on purpose:
    every tier translates every language, so a locale can be 100% translated and reach nobody because
    its owner has not enabled it. Merging them would report either a coverage figure nobody is served
    by, or a delivery figure that understates what is ready — the two mistakes `docs/28` was rewritten
    to stop making.

    Readable whether or not the account is in good standing: a customer behind on an invoice may still
    see what they have already paid for. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslation
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTranslation]:
    """Whether this site is translated, and how far along it is.

     The state of Site Translation for one site: whether it is bought, which tier, how many words and
    documents we measured, when we last read the site, and per-locale progress.

    **A site with no subscription is a `200`, not a `404`.** The screen needs to render the offer, and
    "not bought" is an answer about a site that exists — returning `404` would make a site the customer
    owns look missing.

    `locales[]` reports every language with its own counts, and `served` says whether the customer has
    switched that language on for visitors. ⛔ `translated` and `served` are separate numbers on purpose:
    every tier translates every language, so a locale can be 100% translated and reach nobody because
    its owner has not enabled it. Merging them would report either a coverage figure nobody is served
    by, or a delivery figure that understates what is ready — the two mistakes `docs/28` was rewritten
    to stop making.

    Readable whether or not the account is in good standing: a customer behind on an invoice may still
    see what they have already paid for. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTranslation]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteTranslation | None:
    """Whether this site is translated, and how far along it is.

     The state of Site Translation for one site: whether it is bought, which tier, how many words and
    documents we measured, when we last read the site, and per-locale progress.

    **A site with no subscription is a `200`, not a `404`.** The screen needs to render the offer, and
    "not bought" is an answer about a site that exists — returning `404` would make a site the customer
    owns look missing.

    `locales[]` reports every language with its own counts, and `served` says whether the customer has
    switched that language on for visitors. ⛔ `translated` and `served` are separate numbers on purpose:
    every tier translates every language, so a locale can be 100% translated and reach nobody because
    its owner has not enabled it. Merging them would report either a coverage figure nobody is served
    by, or a delivery figure that understates what is ready — the two mistakes `docs/28` was rewritten
    to stop making.

    Readable whether or not the account is in good standing: a customer behind on an invoice may still
    see what they have already paid for. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTranslation
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
