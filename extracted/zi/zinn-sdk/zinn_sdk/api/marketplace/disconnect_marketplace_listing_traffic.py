from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_traffic_verification import MarketplaceTrafficVerification
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/marketplace/listings/{listing_id}/traffic-verification".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | MarketplaceTrafficVerification | None:
    if response.status_code == 202:
        response_202 = MarketplaceTrafficVerification.from_dict(response.json())

        return response_202

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | Error | MarketplaceTrafficVerification]:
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
) -> Response[Any | Error | MarketplaceTrafficVerification]:
    """Disconnect Google Analytics from your listing.

     Requires `marketplace.sell` in the seller's organisation. Forgets the stored token (Vault) and
    deletes the figures, and takes the badge off the public listing. It does NOT revoke at Google,
    because Google's revoke withdraws the whole account's grant to Zinn®'s one Google app (every other
    listing, Zinn® SEO site and report sink connected with that account would stop). Remove Zinn®'s
    access at Google, if wanted, at myaccount.google.com/permissions.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | MarketplaceTrafficVerification]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | MarketplaceTrafficVerification | None:
    """Disconnect Google Analytics from your listing.

     Requires `marketplace.sell` in the seller's organisation. Forgets the stored token (Vault) and
    deletes the figures, and takes the badge off the public listing. It does NOT revoke at Google,
    because Google's revoke withdraws the whole account's grant to Zinn®'s one Google app (every other
    listing, Zinn® SEO site and report sink connected with that account would stop). Remove Zinn®'s
    access at Google, if wanted, at myaccount.google.com/permissions.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | MarketplaceTrafficVerification
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error | MarketplaceTrafficVerification]:
    """Disconnect Google Analytics from your listing.

     Requires `marketplace.sell` in the seller's organisation. Forgets the stored token (Vault) and
    deletes the figures, and takes the badge off the public listing. It does NOT revoke at Google,
    because Google's revoke withdraws the whole account's grant to Zinn®'s one Google app (every other
    listing, Zinn® SEO site and report sink connected with that account would stop). Remove Zinn®'s
    access at Google, if wanted, at myaccount.google.com/permissions.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | MarketplaceTrafficVerification]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | MarketplaceTrafficVerification | None:
    """Disconnect Google Analytics from your listing.

     Requires `marketplace.sell` in the seller's organisation. Forgets the stored token (Vault) and
    deletes the figures, and takes the badge off the public listing. It does NOT revoke at Google,
    because Google's revoke withdraws the whole account's grant to Zinn®'s one Google app (every other
    listing, Zinn® SEO site and report sink connected with that account would stop). Remove Zinn®'s
    access at Google, if wanted, at myaccount.google.com/permissions.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | MarketplaceTrafficVerification
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
