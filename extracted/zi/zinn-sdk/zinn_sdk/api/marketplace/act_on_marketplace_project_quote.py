from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.act_on_marketplace_project_quote_action import ActOnMarketplaceProjectQuoteAction
from ...models.error import Error
from ...models.marketplace_project_quote import MarketplaceProjectQuote
from ...types import Response


def _get_kwargs(
    project_id: UUID,
    quote_id: UUID,
    action: ActOnMarketplaceProjectQuoteAction,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/projects/{project_id}/quotes/{quote_id}/{action}".format(
            project_id=quote(str(project_id), safe=""),
            quote_id=quote(str(quote_id), safe=""),
            action=quote(str(action), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceProjectQuote | None:
    if response.status_code == 200:
        response_200 = MarketplaceProjectQuote.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MarketplaceProjectQuote]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    project_id: UUID,
    quote_id: UUID,
    action: ActOnMarketplaceProjectQuoteAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceProjectQuote]:
    """Accept or decline a quote (buyer), or withdraw it (freelancer).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. `accept`
    creates a package on the freelancer's listing RESERVED for the buyer's org — inactive, so no
    storefront shows it, buyable once and only by that org — marks the project awarded and declines the
    other open quotes. Put `listing_package_id` in the basket to pay: payment, the held payout (escrow),
    delivery, acceptance and disputes are the ordinary marketplace order flow.

    Args:
        project_id (UUID):
        quote_id (UUID):
        action (ActOnMarketplaceProjectQuoteAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceProjectQuote]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        quote_id=quote_id,
        action=action,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    project_id: UUID,
    quote_id: UUID,
    action: ActOnMarketplaceProjectQuoteAction,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceProjectQuote | None:
    """Accept or decline a quote (buyer), or withdraw it (freelancer).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. `accept`
    creates a package on the freelancer's listing RESERVED for the buyer's org — inactive, so no
    storefront shows it, buyable once and only by that org — marks the project awarded and declines the
    other open quotes. Put `listing_package_id` in the basket to pay: payment, the held payout (escrow),
    delivery, acceptance and disputes are the ordinary marketplace order flow.

    Args:
        project_id (UUID):
        quote_id (UUID):
        action (ActOnMarketplaceProjectQuoteAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceProjectQuote
    """

    return sync_detailed(
        project_id=project_id,
        quote_id=quote_id,
        action=action,
        client=client,
    ).parsed


async def asyncio_detailed(
    project_id: UUID,
    quote_id: UUID,
    action: ActOnMarketplaceProjectQuoteAction,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceProjectQuote]:
    """Accept or decline a quote (buyer), or withdraw it (freelancer).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. `accept`
    creates a package on the freelancer's listing RESERVED for the buyer's org — inactive, so no
    storefront shows it, buyable once and only by that org — marks the project awarded and declines the
    other open quotes. Put `listing_package_id` in the basket to pay: payment, the held payout (escrow),
    delivery, acceptance and disputes are the ordinary marketplace order flow.

    Args:
        project_id (UUID):
        quote_id (UUID):
        action (ActOnMarketplaceProjectQuoteAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceProjectQuote]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        quote_id=quote_id,
        action=action,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    project_id: UUID,
    quote_id: UUID,
    action: ActOnMarketplaceProjectQuoteAction,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceProjectQuote | None:
    """Accept or decline a quote (buyer), or withdraw it (freelancer).

     The buyer's side requires `billing.payment.manage`, the seller's side `marketplace.sell`. `accept`
    creates a package on the freelancer's listing RESERVED for the buyer's org — inactive, so no
    storefront shows it, buyable once and only by that org — marks the project awarded and declines the
    other open quotes. Put `listing_package_id` in the basket to pay: payment, the held payout (escrow),
    delivery, acceptance and disputes are the ordinary marketplace order flow.

    Args:
        project_id (UUID):
        quote_id (UUID):
        action (ActOnMarketplaceProjectQuoteAction):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceProjectQuote
    """

    return (
        await asyncio_detailed(
            project_id=project_id,
            quote_id=quote_id,
            action=action,
            client=client,
        )
    ).parsed
