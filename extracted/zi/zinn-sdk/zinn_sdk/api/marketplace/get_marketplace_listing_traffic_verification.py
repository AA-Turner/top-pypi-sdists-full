from http import HTTPStatus
from typing import Any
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
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/traffic-verification".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceTrafficVerification | None:
    if response.status_code == 200:
        response_200 = MarketplaceTrafficVerification.from_dict(response.json())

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
) -> Response[Error | MarketplaceTrafficVerification]:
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
) -> Response[Error | MarketplaceTrafficVerification]:
    """The GA4 verified-traffic connection on your listing.

     `Not_connected`, `awaiting_property` (Google said yes, pick the property), `active` (figures on the
    listing), `needs_reconnect` (Google no longer accepts the grant) or `disconnecting` (you
    disconnected: the figures are gone and nothing is read, and our copy of the key is still being
    deleted; tried again every five minutes until it is gone). Never the token: it lives in Vault.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceTrafficVerification]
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
) -> Error | MarketplaceTrafficVerification | None:
    """The GA4 verified-traffic connection on your listing.

     `Not_connected`, `awaiting_property` (Google said yes, pick the property), `active` (figures on the
    listing), `needs_reconnect` (Google no longer accepts the grant) or `disconnecting` (you
    disconnected: the figures are gone and nothing is read, and our copy of the key is still being
    deleted; tried again every five minutes until it is gone). Never the token: it lives in Vault.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceTrafficVerification
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceTrafficVerification]:
    """The GA4 verified-traffic connection on your listing.

     `Not_connected`, `awaiting_property` (Google said yes, pick the property), `active` (figures on the
    listing), `needs_reconnect` (Google no longer accepts the grant) or `disconnecting` (you
    disconnected: the figures are gone and nothing is read, and our copy of the key is still being
    deleted; tried again every five minutes until it is gone). Never the token: it lives in Vault.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceTrafficVerification]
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
) -> Error | MarketplaceTrafficVerification | None:
    """The GA4 verified-traffic connection on your listing.

     `Not_connected`, `awaiting_property` (Google said yes, pick the property), `active` (figures on the
    listing), `needs_reconnect` (Google no longer accepts the grant) or `disconnecting` (you
    disconnected: the figures are gone and nothing is read, and our copy of the key is still being
    deleted; tried again every five minutes until it is gone). Never the token: it lives in Vault.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceTrafficVerification
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
