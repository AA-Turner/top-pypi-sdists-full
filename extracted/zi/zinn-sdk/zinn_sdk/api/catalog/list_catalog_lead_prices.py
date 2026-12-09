from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_catalog_lead_prices_response_200 import ListCatalogLeadPricesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/lead-prices",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | ListCatalogLeadPricesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCatalogLeadPricesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | ListCatalogLeadPricesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ListCatalogLeadPricesResponse200]:
    """What one lead costs, for public pages.

     The two per-lead prices the Zinn® Leads store charges, in millionths of a US dollar (integers, never
    floats): a lead from the stored store (`stored_micros`) and a new lead found live by a licensed
    vendor (`live_find_micros`). Read from the same rows the wallet debit charges, so a marketing page
    quotes the figure a purchase pays. Public; cached for 60 seconds with a strong ETag.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListCatalogLeadPricesResponse200]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | ListCatalogLeadPricesResponse200 | None:
    """What one lead costs, for public pages.

     The two per-lead prices the Zinn® Leads store charges, in millionths of a US dollar (integers, never
    floats): a lead from the stored store (`stored_micros`) and a new lead found live by a licensed
    vendor (`live_find_micros`). Read from the same rows the wallet debit charges, so a marketing page
    quotes the figure a purchase pays. Public; cached for 60 seconds with a strong ETag.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListCatalogLeadPricesResponse200
    """

    return sync_detailed(
        client=client,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | ListCatalogLeadPricesResponse200]:
    """What one lead costs, for public pages.

     The two per-lead prices the Zinn® Leads store charges, in millionths of a US dollar (integers, never
    floats): a lead from the stored store (`stored_micros`) and a new lead found live by a licensed
    vendor (`live_find_micros`). Read from the same rows the wallet debit charges, so a marketing page
    quotes the figure a purchase pays. Public; cached for 60 seconds with a strong ETag.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | ListCatalogLeadPricesResponse200]
    """

    kwargs = _get_kwargs(
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | ListCatalogLeadPricesResponse200 | None:
    """What one lead costs, for public pages.

     The two per-lead prices the Zinn® Leads store charges, in millionths of a US dollar (integers, never
    floats): a lead from the stored store (`stored_micros`) and a new lead found live by a licensed
    vendor (`live_find_micros`). Read from the same rows the wallet debit charges, so a marketing page
    quotes the figure a purchase pays. Public; cached for 60 seconds with a strong ETag.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | ListCatalogLeadPricesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            if_none_match=if_none_match,
        )
    ).parsed
