from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sign_marketplace_listing_nda_body import SignMarketplaceListingNdaBody
from ...models.sign_marketplace_listing_nda_response_201 import SignMarketplaceListingNdaResponse201
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: SignMarketplaceListingNdaBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/nda".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SignMarketplaceListingNdaResponse201 | None:
    if response.status_code == 201:
        response_201 = SignMarketplaceListingNdaResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SignMarketplaceListingNdaResponse201]:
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
    body: SignMarketplaceListingNdaBody,
) -> Response[Error | SignMarketplaceListingNdaResponse201]:
    """Sign a listing's NDA for your organisation.

     Requires `billing.payment.manage` in your organisation. Send the `locale` and `shown_sha256` you
    were shown; the engine recomputes the text and refuses a mismatch (409 `textChanged`). Records the
    signer, organisation, time, IP address, browser and both hashes. A member of several organisations
    names one with `org_id` (or `X-Zinn-Org`). Audited as `marketplace.deal_room.nda_signed`. Signing
    again returns the existing signature. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (SignMarketplaceListingNdaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignMarketplaceListingNdaResponse201]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SignMarketplaceListingNdaBody,
) -> Error | SignMarketplaceListingNdaResponse201 | None:
    """Sign a listing's NDA for your organisation.

     Requires `billing.payment.manage` in your organisation. Send the `locale` and `shown_sha256` you
    were shown; the engine recomputes the text and refuses a mismatch (409 `textChanged`). Records the
    signer, organisation, time, IP address, browser and both hashes. A member of several organisations
    names one with `org_id` (or `X-Zinn-Org`). Audited as `marketplace.deal_room.nda_signed`. Signing
    again returns the existing signature. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (SignMarketplaceListingNdaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignMarketplaceListingNdaResponse201
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SignMarketplaceListingNdaBody,
) -> Response[Error | SignMarketplaceListingNdaResponse201]:
    """Sign a listing's NDA for your organisation.

     Requires `billing.payment.manage` in your organisation. Send the `locale` and `shown_sha256` you
    were shown; the engine recomputes the text and refuses a mismatch (409 `textChanged`). Records the
    signer, organisation, time, IP address, browser and both hashes. A member of several organisations
    names one with `org_id` (or `X-Zinn-Org`). Audited as `marketplace.deal_room.nda_signed`. Signing
    again returns the existing signature. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (SignMarketplaceListingNdaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SignMarketplaceListingNdaResponse201]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SignMarketplaceListingNdaBody,
) -> Error | SignMarketplaceListingNdaResponse201 | None:
    """Sign a listing's NDA for your organisation.

     Requires `billing.payment.manage` in your organisation. Send the `locale` and `shown_sha256` you
    were shown; the engine recomputes the text and refuses a mismatch (409 `textChanged`). Records the
    signer, organisation, time, IP address, browser and both hashes. A member of several organisations
    names one with `org_id` (or `X-Zinn-Org`). Audited as `marketplace.deal_room.nda_signed`. Signing
    again returns the existing signature. New business here has moved to Zinn Hub®: `422` with detail
    code `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no
    address, for a branded reseller's client).

    Args:
        listing_id (UUID):
        body (SignMarketplaceListingNdaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SignMarketplaceListingNdaResponse201
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
