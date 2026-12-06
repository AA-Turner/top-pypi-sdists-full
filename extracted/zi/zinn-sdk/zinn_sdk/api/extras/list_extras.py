from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.extra_list import ExtraList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    site_id: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params["locale"] = locale

    params["site_id"] = site_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/extras",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | ExtraList | None:
    if response.status_code == 200:
        response_200 = ExtraList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | ExtraList]:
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
    locale: str | Unset = UNSET,
    site_id: str | Unset = UNSET,
) -> Response[Error | ExtraList]:
    """List purchasable services.

     The extras (services) catalog — DB maintenance, SSL setup, managed migration, malware cleanup, and
    more. Optionally filtered to those offered on a product line. Requires `billing.view`.

    **`price` is in the org's billing currency** (`Organization.default_currency`, CHK-D r10: an org's
    orders are priced in the purse its credit sits in, so credit can pay them); only when the org cannot
    be resolved does `X-Zinn-Currency` choose. `Extra` rows are stored in the base currency only (there
    is no per-currency price table as plans have), so each price is converted per request from the
    cached FX rates and `price.currency` reports the code actually used — which falls back to the base
    currency when the requested one has no stored rate, rather than labelling an unconverted amount with
    the requested symbol. `purchaseExtra` applies the **same** conversion and captures it, so the amount
    shown here is the amount billed.

    Args:
        product_line (str | Unset):
        locale (str | Unset):
        site_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraList]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        locale=locale,
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    site_id: str | Unset = UNSET,
) -> Error | ExtraList | None:
    """List purchasable services.

     The extras (services) catalog — DB maintenance, SSL setup, managed migration, malware cleanup, and
    more. Optionally filtered to those offered on a product line. Requires `billing.view`.

    **`price` is in the org's billing currency** (`Organization.default_currency`, CHK-D r10: an org's
    orders are priced in the purse its credit sits in, so credit can pay them); only when the org cannot
    be resolved does `X-Zinn-Currency` choose. `Extra` rows are stored in the base currency only (there
    is no per-currency price table as plans have), so each price is converted per request from the
    cached FX rates and `price.currency` reports the code actually used — which falls back to the base
    currency when the requested one has no stored rate, rather than labelling an unconverted amount with
    the requested symbol. `purchaseExtra` applies the **same** conversion and captures it, so the amount
    shown here is the amount billed.

    Args:
        product_line (str | Unset):
        locale (str | Unset):
        site_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraList
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
        locale=locale,
        site_id=site_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    site_id: str | Unset = UNSET,
) -> Response[Error | ExtraList]:
    """List purchasable services.

     The extras (services) catalog — DB maintenance, SSL setup, managed migration, malware cleanup, and
    more. Optionally filtered to those offered on a product line. Requires `billing.view`.

    **`price` is in the org's billing currency** (`Organization.default_currency`, CHK-D r10: an org's
    orders are priced in the purse its credit sits in, so credit can pay them); only when the org cannot
    be resolved does `X-Zinn-Currency` choose. `Extra` rows are stored in the base currency only (there
    is no per-currency price table as plans have), so each price is converted per request from the
    cached FX rates and `price.currency` reports the code actually used — which falls back to the base
    currency when the requested one has no stored rate, rather than labelling an unconverted amount with
    the requested symbol. `purchaseExtra` applies the **same** conversion and captures it, so the amount
    shown here is the amount billed.

    Args:
        product_line (str | Unset):
        locale (str | Unset):
        site_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ExtraList]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        locale=locale,
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    site_id: str | Unset = UNSET,
) -> Error | ExtraList | None:
    """List purchasable services.

     The extras (services) catalog — DB maintenance, SSL setup, managed migration, malware cleanup, and
    more. Optionally filtered to those offered on a product line. Requires `billing.view`.

    **`price` is in the org's billing currency** (`Organization.default_currency`, CHK-D r10: an org's
    orders are priced in the purse its credit sits in, so credit can pay them); only when the org cannot
    be resolved does `X-Zinn-Currency` choose. `Extra` rows are stored in the base currency only (there
    is no per-currency price table as plans have), so each price is converted per request from the
    cached FX rates and `price.currency` reports the code actually used — which falls back to the base
    currency when the requested one has no stored rate, rather than labelling an unconverted amount with
    the requested symbol. `purchaseExtra` applies the **same** conversion and captures it, so the amount
    shown here is the amount billed.

    Args:
        product_line (str | Unset):
        locale (str | Unset):
        site_id (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ExtraList
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
            locale=locale,
            site_id=site_id,
        )
    ).parsed
