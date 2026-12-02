from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_message_list import MarketplaceMessageList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/enquiries".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceMessageList | None:
    if response.status_code == 200:
        response_200 = MarketplaceMessageList.from_dict(response.json())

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
) -> Response[Error | MarketplaceMessageList]:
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
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceMessageList]:
    """The pre-sales conversation about one listing.

     docs/133 D26. The highest-risk surface on the platform, because nothing is paid and there is
    therefore nothing to lose by taking the conversation elsewhere. The contact policy leans hardest
    here.

    Keyed on the listing and the enquirer, not on the seller: a buyer asking about two of a seller's
    listings is having two conversations, and merging them produces a thread where neither party can
    tell which asset a question was about.

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessageList]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        org_id=org_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceMessageList | None:
    """The pre-sales conversation about one listing.

     docs/133 D26. The highest-risk surface on the platform, because nothing is paid and there is
    therefore nothing to lose by taking the conversation elsewhere. The contact policy leans hardest
    here.

    Keyed on the listing and the enquirer, not on the seller: a buyer asking about two of a seller's
    listings is having two conversations, and merging them produces a thread where neither party can
    tell which asset a question was about.

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessageList
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        org_id=org_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplaceMessageList]:
    """The pre-sales conversation about one listing.

     docs/133 D26. The highest-risk surface on the platform, because nothing is paid and there is
    therefore nothing to lose by taking the conversation elsewhere. The contact policy leans hardest
    here.

    Keyed on the listing and the enquirer, not on the seller: a buyer asking about two of a seller's
    listings is having two conversations, and merging them produces a thread where neither party can
    tell which asset a question was about.

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceMessageList]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        org_id=org_id,
        locale=locale,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplaceMessageList | None:
    """The pre-sales conversation about one listing.

     docs/133 D26. The highest-risk surface on the platform, because nothing is paid and there is
    therefore nothing to lose by taking the conversation elsewhere. The contact policy leans hardest
    here.

    Keyed on the listing and the enquirer, not on the seller: a buyer asking about two of a seller's
    listings is having two conversations, and merging them produces a thread where neither party can
    tell which asset a question was about.

    Args:
        listing_id (UUID):
        org_id (UUID | Unset):
        locale (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceMessageList
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            org_id=org_id,
            locale=locale,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
