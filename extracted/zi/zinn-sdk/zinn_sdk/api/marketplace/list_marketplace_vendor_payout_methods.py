from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_payout_method_list import MarketplacePayoutMethodList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/vendor/payout-methods",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePayoutMethodList | None:
    if response.status_code == 200:
        response_200 = MarketplacePayoutMethodList.from_dict(response.json())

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
) -> Response[Error | MarketplacePayoutMethodList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutMethodList]:
    """Where this seller can be paid, and the rails they may choose (PayPal, bank, crypto).

     docs/82 §7c. ⛔ The destination is **masked** — enough for the seller to recognise which of their
    accounts it is, never enough to reproduce it. A wallet address on a screen is a wallet address in a
    screenshot.

    The `rails` block carries each rail's **minimum and fee note**, because docs/82 §7 requires the
    seller to see them *where they choose the rail*: "the rail they pick changes what they actually
    receive", and a fee discovered on the statement is a support ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethodList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutMethodList | None:
    """Where this seller can be paid, and the rails they may choose (PayPal, bank, crypto).

     docs/82 §7c. ⛔ The destination is **masked** — enough for the seller to recognise which of their
    accounts it is, never enough to reproduce it. A wallet address on a screen is a wallet address in a
    screenshot.

    The `rails` block carries each rail's **minimum and fee note**, because docs/82 §7 requires the
    seller to see them *where they choose the rail*: "the rail they pick changes what they actually
    receive", and a fee discovered on the statement is a support ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethodList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplacePayoutMethodList]:
    """Where this seller can be paid, and the rails they may choose (PayPal, bank, crypto).

     docs/82 §7c. ⛔ The destination is **masked** — enough for the seller to recognise which of their
    accounts it is, never enough to reproduce it. A wallet address on a screen is a wallet address in a
    screenshot.

    The `rails` block carries each rail's **minimum and fee note**, because docs/82 §7 requires the
    seller to see them *where they choose the rail*: "the rail they pick changes what they actually
    receive", and a fee discovered on the statement is a support ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePayoutMethodList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplacePayoutMethodList | None:
    """Where this seller can be paid, and the rails they may choose (PayPal, bank, crypto).

     docs/82 §7c. ⛔ The destination is **masked** — enough for the seller to recognise which of their
    accounts it is, never enough to reproduce it. A wallet address on a screen is a wallet address in a
    screenshot.

    The `rails` block carries each rail's **minimum and fee note**, because docs/82 §7 requires the
    seller to see them *where they choose the rail*: "the rail they pick changes what they actually
    receive", and a fee discovered on the statement is a support ticket.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePayoutMethodList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
