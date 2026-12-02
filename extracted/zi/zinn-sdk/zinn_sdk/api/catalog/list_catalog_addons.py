from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_catalog_addons_response_200 import ListCatalogAddonsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/app/addons",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListCatalogAddonsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCatalogAddonsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListCatalogAddonsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | ListCatalogAddonsResponse200]:
    """List the add-ons a hosting order can carry, priced in every currency we can.

     Every add-on we sell (the same rows the cart and `createPartnerHostingOrder` accept): its `code`,
    name, summary, `interval` (`one_off` or `monthly`), how it is fulfilled, the product lines it is
    sold on (`all_lines` is true when it is sold on every line), and its price per currency in integer
    minor units. A currency we hold no exchange rate for is omitted from `prices` rather than listed at
    the USD figure. Pass `currency` to narrow `prices` to the one you sell in — take that entry, never
    the first. Signed-in, non-tenant data: every caller sees the same list.

    Args:
        product_line (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCatalogAddonsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | ListCatalogAddonsResponse200 | None:
    """List the add-ons a hosting order can carry, priced in every currency we can.

     Every add-on we sell (the same rows the cart and `createPartnerHostingOrder` accept): its `code`,
    name, summary, `interval` (`one_off` or `monthly`), how it is fulfilled, the product lines it is
    sold on (`all_lines` is true when it is sold on every line), and its price per currency in integer
    minor units. A currency we hold no exchange rate for is omitted from `prices` rather than listed at
    the USD figure. Pass `currency` to narrow `prices` to the one you sell in — take that entry, never
    the first. Signed-in, non-tenant data: every caller sees the same list.

    Args:
        product_line (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCatalogAddonsResponse200
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Response[Error | ListCatalogAddonsResponse200]:
    """List the add-ons a hosting order can carry, priced in every currency we can.

     Every add-on we sell (the same rows the cart and `createPartnerHostingOrder` accept): its `code`,
    name, summary, `interval` (`one_off` or `monthly`), how it is fulfilled, the product lines it is
    sold on (`all_lines` is true when it is sold on every line), and its price per currency in integer
    minor units. A currency we hold no exchange rate for is omitted from `prices` rather than listed at
    the USD figure. Pass `currency` to narrow `prices` to the one you sell in — take that entry, never
    the first. Signed-in, non-tenant data: every caller sees the same list.

    Args:
        product_line (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCatalogAddonsResponse200]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
) -> Error | ListCatalogAddonsResponse200 | None:
    """List the add-ons a hosting order can carry, priced in every currency we can.

     Every add-on we sell (the same rows the cart and `createPartnerHostingOrder` accept): its `code`,
    name, summary, `interval` (`one_off` or `monthly`), how it is fulfilled, the product lines it is
    sold on (`all_lines` is true when it is sold on every line), and its price per currency in integer
    minor units. A currency we hold no exchange rate for is omitted from `prices` rather than listed at
    the USD figure. Pass `currency` to narrow `prices` to the one you sell in — take that entry, never
    the first. Signed-in, non-tenant data: every caller sees the same list.

    Args:
        product_line (str | Unset):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCatalogAddonsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
            currency=currency,
        )
    ).parsed
