from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_v2_catalogue import SeoV2Catalogue
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/catalogue",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoV2Catalogue | None:
    if response.status_code == 200:
        response_200 = SeoV2Catalogue.from_dict(response.json())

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
) -> Response[Error | SeoV2Catalogue]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    currency: str | Unset = UNSET,
) -> Response[Error | SeoV2Catalogue]:
    """Every live SEO product V2 sells, its price, and what this site's account holds.

     The live catalogue rows (code, name, price, currency, monthly or one-off) of every product category
    the Zinn® SEO plugin offers, each with the plugin screen and context that offers it, read through
    the storefront's own active / public / deliverable filters and price conversion — so a new product
    or price appears in the plugin with no release. `owned` lists the account's held purchases of them.
    Spends nothing.

    Args:
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoV2Catalogue]
    """

    kwargs = _get_kwargs(
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    currency: str | Unset = UNSET,
) -> Error | SeoV2Catalogue | None:
    """Every live SEO product V2 sells, its price, and what this site's account holds.

     The live catalogue rows (code, name, price, currency, monthly or one-off) of every product category
    the Zinn® SEO plugin offers, each with the plugin screen and context that offers it, read through
    the storefront's own active / public / deliverable filters and price conversion — so a new product
    or price appears in the plugin with no release. `owned` lists the account's held purchases of them.
    Spends nothing.

    Args:
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoV2Catalogue
    """

    return sync_detailed(
        client=client,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    currency: str | Unset = UNSET,
) -> Response[Error | SeoV2Catalogue]:
    """Every live SEO product V2 sells, its price, and what this site's account holds.

     The live catalogue rows (code, name, price, currency, monthly or one-off) of every product category
    the Zinn® SEO plugin offers, each with the plugin screen and context that offers it, read through
    the storefront's own active / public / deliverable filters and price conversion — so a new product
    or price appears in the plugin with no release. `owned` lists the account's held purchases of them.
    Spends nothing.

    Args:
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoV2Catalogue]
    """

    kwargs = _get_kwargs(
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    currency: str | Unset = UNSET,
) -> Error | SeoV2Catalogue | None:
    """Every live SEO product V2 sells, its price, and what this site's account holds.

     The live catalogue rows (code, name, price, currency, monthly or one-off) of every product category
    the Zinn® SEO plugin offers, each with the plugin screen and context that offers it, read through
    the storefront's own active / public / deliverable filters and price conversion — so a new product
    or price appears in the plugin with no release. `owned` lists the account's held purchases of them.
    Spends nothing.

    Args:
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoV2Catalogue
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
        )
    ).parsed
