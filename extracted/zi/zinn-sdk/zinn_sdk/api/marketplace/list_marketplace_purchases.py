from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_purchase_list import MarketplacePurchaseList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/purchases",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplacePurchaseList | None:
    if response.status_code == 200:
        response_200 = MarketplacePurchaseList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplacePurchaseList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplacePurchaseList]:
    """Everything this org has bought on the marketplace.

     The buyer's side of a sale. A `Sale` is a genuinely two-party record — one row, two audiences — so
    this and `listMarketplaceVendorSales` read the same table and return deliberately different
    payloads. Mirroring the money into a second table is how two copies of one balance come to disagree.

    Declared before `/v1/marketplace/{vertical}/{slug}` in the router: that route is two free segments
    and would otherwise swallow the vendor routes below.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePurchaseList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplacePurchaseList | None:
    """Everything this org has bought on the marketplace.

     The buyer's side of a sale. A `Sale` is a genuinely two-party record — one row, two audiences — so
    this and `listMarketplaceVendorSales` read the same table and return deliberately different
    payloads. Mirroring the money into a second table is how two copies of one balance come to disagree.

    Declared before `/v1/marketplace/{vertical}/{slug}` in the router: that route is two free segments
    and would otherwise swallow the vendor routes below.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePurchaseList
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | MarketplacePurchaseList]:
    """Everything this org has bought on the marketplace.

     The buyer's side of a sale. A `Sale` is a genuinely two-party record — one row, two audiences — so
    this and `listMarketplaceVendorSales` read the same table and return deliberately different
    payloads. Mirroring the money into a second table is how two copies of one balance come to disagree.

    Declared before `/v1/marketplace/{vertical}/{slug}` in the router: that route is two free segments
    and would otherwise swallow the vendor routes below.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplacePurchaseList]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | MarketplacePurchaseList | None:
    """Everything this org has bought on the marketplace.

     The buyer's side of a sale. A `Sale` is a genuinely two-party record — one row, two audiences — so
    this and `listMarketplaceVendorSales` read the same table and return deliberately different
    payloads. Mirroring the money into a second table is how two copies of one balance come to disagree.

    Declared before `/v1/marketplace/{vertical}/{slug}` in the router: that route is two free segments
    and would otherwise swallow the vendor routes below.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplacePurchaseList
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
