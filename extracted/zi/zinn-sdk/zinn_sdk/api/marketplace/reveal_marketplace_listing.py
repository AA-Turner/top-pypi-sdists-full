from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_reveal import MarketplaceReveal
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/reveal".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceReveal | None:
    if response.status_code == 200:
        response_200 = MarketplaceReveal.from_dict(response.json())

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
) -> Response[Error | MarketplaceReveal]:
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
) -> Response[Error | MarketplaceReveal]:
    """The identifying value behind the mask (authenticated).

     docs/83 §3. The masking rule is "not signed in", and a crawler is never signed in — so this is a
    SEPARATE authenticated endpoint rather than a richer variant of the public page. A user-agent branch
    would be cloaking, and the penalty lands on the whole storefront.

    ⚠️ Today the gate is "signed in". M4 tightens it to "has bought" when orders exist; that is the
    honest state rather than the final one.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceReveal]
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
) -> Error | MarketplaceReveal | None:
    """The identifying value behind the mask (authenticated).

     docs/83 §3. The masking rule is "not signed in", and a crawler is never signed in — so this is a
    SEPARATE authenticated endpoint rather than a richer variant of the public page. A user-agent branch
    would be cloaking, and the penalty lands on the whole storefront.

    ⚠️ Today the gate is "signed in". M4 tightens it to "has bought" when orders exist; that is the
    honest state rather than the final one.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceReveal
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceReveal]:
    """The identifying value behind the mask (authenticated).

     docs/83 §3. The masking rule is "not signed in", and a crawler is never signed in — so this is a
    SEPARATE authenticated endpoint rather than a richer variant of the public page. A user-agent branch
    would be cloaking, and the penalty lands on the whole storefront.

    ⚠️ Today the gate is "signed in". M4 tightens it to "has bought" when orders exist; that is the
    honest state rather than the final one.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceReveal]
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
) -> Error | MarketplaceReveal | None:
    """The identifying value behind the mask (authenticated).

     docs/83 §3. The masking rule is "not signed in", and a crawler is never signed in — so this is a
    SEPARATE authenticated endpoint rather than a richer variant of the public page. A user-agent branch
    would be cloaking, and the penalty lands on the whole storefront.

    ⚠️ Today the gate is "signed in". M4 tightens it to "has bought" when orders exist; that is the
    honest state rather than the final one.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceReveal
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
