from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_listing_nda_response_200 import GetMarketplaceListingNdaResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/nda".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetMarketplaceListingNdaResponse200 | None:
    if response.status_code == 200:
        response_200 = GetMarketplaceListingNdaResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetMarketplaceListingNdaResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | GetMarketplaceListingNdaResponse200]:
    """A live listing's NDA in your language, and whether your organisation has signed.

     s1014 L69 (docs/1068 §6). `nda` is null when the listing asks for no NDA. The text is shown whole in
    `locale` or, until every paragraph is translated, whole in English (never mixed) — `nda.locale` is
    the language actually shown. `shown_sha256` is what you send back to sign.

    Args:
        listing_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceListingNdaResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | GetMarketplaceListingNdaResponse200 | None:
    """A live listing's NDA in your language, and whether your organisation has signed.

     s1014 L69 (docs/1068 §6). `nda` is null when the listing asks for no NDA. The text is shown whole in
    `locale` or, until every paragraph is translated, whole in English (never mixed) — `nda.locale` is
    the language actually shown. `shown_sha256` is what you send back to sign.

    Args:
        listing_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceListingNdaResponse200
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | GetMarketplaceListingNdaResponse200]:
    """A live listing's NDA in your language, and whether your organisation has signed.

     s1014 L69 (docs/1068 §6). `nda` is null when the listing asks for no NDA. The text is shown whole in
    `locale` or, until every paragraph is translated, whole in English (never mixed) — `nda.locale` is
    the language actually shown. `shown_sha256` is what you send back to sign.

    Args:
        listing_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceListingNdaResponse200]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | GetMarketplaceListingNdaResponse200 | None:
    """A live listing's NDA in your language, and whether your organisation has signed.

     s1014 L69 (docs/1068 §6). `nda` is null when the listing asks for no NDA. The text is shown whole in
    `locale` or, until every paragraph is translated, whole in English (never mixed) — `nda.locale` is
    the language actually shown. `shown_sha256` is what you send back to sign.

    Args:
        listing_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceListingNdaResponse200
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            locale=locale,
        )
    ).parsed
