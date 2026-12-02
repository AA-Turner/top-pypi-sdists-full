from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_account import SeoAccount
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-connection/account",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SeoAccount | None:
    if response.status_code == 200:
        response_200 = SeoAccount.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SeoAccount]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoAccount]:
    """The site's credit position — balance, 30-day forecast, holds, prices.

     What the plugin's Account screen shows: the organization's Zinn® credit balance, what the site's
    scheduled pay-per-use work will cost over the next 30 days (and the day the balance runs out at that
    rate), the products held for want of credit, the price of each unit, the packs on sale, the auto
    top-up settings, this site's monthly limit and what it has spent this month, and the page to buy
    credits on (open it in a new tab). Answers for an account in bad standing too, so the site can say
    why its tools stopped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAccount]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | SeoAccount | None:
    """The site's credit position — balance, 30-day forecast, holds, prices.

     What the plugin's Account screen shows: the organization's Zinn® credit balance, what the site's
    scheduled pay-per-use work will cost over the next 30 days (and the day the balance runs out at that
    rate), the products held for want of credit, the price of each unit, the packs on sale, the auto
    top-up settings, this site's monthly limit and what it has spent this month, and the page to buy
    credits on (open it in a new tab). Answers for an account in bad standing too, so the site can say
    why its tools stopped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAccount
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | SeoAccount]:
    """The site's credit position — balance, 30-day forecast, holds, prices.

     What the plugin's Account screen shows: the organization's Zinn® credit balance, what the site's
    scheduled pay-per-use work will cost over the next 30 days (and the day the balance runs out at that
    rate), the products held for want of credit, the price of each unit, the packs on sale, the auto
    top-up settings, this site's monthly limit and what it has spent this month, and the page to buy
    credits on (open it in a new tab). Answers for an account in bad standing too, so the site can say
    why its tools stopped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAccount]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | SeoAccount | None:
    """The site's credit position — balance, 30-day forecast, holds, prices.

     What the plugin's Account screen shows: the organization's Zinn® credit balance, what the site's
    scheduled pay-per-use work will cost over the next 30 days (and the day the balance runs out at that
    rate), the products held for want of credit, the price of each unit, the packs on sale, the auto
    top-up settings, this site's monthly limit and what it has spent this month, and the page to buy
    credits on (open it in a new tab). Answers for an account in bad standing too, so the site can say
    why its tools stopped.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAccount
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
