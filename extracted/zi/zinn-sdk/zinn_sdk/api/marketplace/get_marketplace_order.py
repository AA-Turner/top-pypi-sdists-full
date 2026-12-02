from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_order_workspace import MarketplaceOrderWorkspace
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sale_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/orders/{sale_id}".format(
            sale_id=quote(str(sale_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceOrderWorkspace | None:
    if response.status_code == 200:
        response_200 = MarketplaceOrderWorkspace.from_dict(response.json())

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
) -> Response[Error | MarketplaceOrderWorkspace]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceOrderWorkspace]:
    """The order workspace — one order, from your side of it.

     docs/147 §3. The screen where the work actually happens, for whichever party is asking. Before this
    there was a buyer's list and a seller's money screen, and nowhere the work happened.

    The payload leads with `turn` and `waiting_on` because the screen does. The anti-jumble device is
    one question at the top — **whose turn is it, and what is it waiting for** — and it is computed in
    the engine so every client answers it identically rather than each deriving it from six columns.

    `paused` is the revision clock, made visible. Requesting a revision pauses the acceptance window by
    clearing its deadline, which is correct and completely unrenderable: a null deadline looks identical
    to a sale that never had one.

    The commission split is present for the SELLER and null for the buyer. To a buyer the price is the
    price.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderWorkspace]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceOrderWorkspace | None:
    """The order workspace — one order, from your side of it.

     docs/147 §3. The screen where the work actually happens, for whichever party is asking. Before this
    there was a buyer's list and a seller's money screen, and nowhere the work happened.

    The payload leads with `turn` and `waiting_on` because the screen does. The anti-jumble device is
    one question at the top — **whose turn is it, and what is it waiting for** — and it is computed in
    the engine so every client answers it identically rather than each deriving it from six columns.

    `paused` is the revision clock, made visible. Requesting a revision pauses the acceptance window by
    clearing its deadline, which is correct and completely unrenderable: a null deadline looks identical
    to a sale that never had one.

    The commission split is present for the SELLER and null for the buyer. To a buyer the price is the
    price.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceOrderWorkspace
    """

    return sync_detailed(
        sale_id=sale_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceOrderWorkspace]:
    """The order workspace — one order, from your side of it.

     docs/147 §3. The screen where the work actually happens, for whichever party is asking. Before this
    there was a buyer's list and a seller's money screen, and nowhere the work happened.

    The payload leads with `turn` and `waiting_on` because the screen does. The anti-jumble device is
    one question at the top — **whose turn is it, and what is it waiting for** — and it is computed in
    the engine so every client answers it identically rather than each deriving it from six columns.

    `paused` is the revision clock, made visible. Requesting a revision pauses the acceptance window by
    clearing its deadline, which is correct and completely unrenderable: a null deadline looks identical
    to a sale that never had one.

    The commission split is present for the SELLER and null for the buyer. To a buyer the price is the
    price.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceOrderWorkspace]
    """

    kwargs = _get_kwargs(
        sale_id=sale_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sale_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceOrderWorkspace | None:
    """The order workspace — one order, from your side of it.

     docs/147 §3. The screen where the work actually happens, for whichever party is asking. Before this
    there was a buyer's list and a seller's money screen, and nowhere the work happened.

    The payload leads with `turn` and `waiting_on` because the screen does. The anti-jumble device is
    one question at the top — **whose turn is it, and what is it waiting for** — and it is computed in
    the engine so every client answers it identically rather than each deriving it from six columns.

    `paused` is the revision clock, made visible. Requesting a revision pauses the acceptance window by
    clearing its deadline, which is correct and completely unrenderable: a null deadline looks identical
    to a sale that never had one.

    The commission split is present for the SELLER and null for the buyer. To a buyer the price is the
    price.

    Args:
        sale_id (UUID):
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceOrderWorkspace
    """

    return (
        await asyncio_detailed(
            sale_id=sale_id,
            client=client,
            locale=locale,
        )
    ).parsed
