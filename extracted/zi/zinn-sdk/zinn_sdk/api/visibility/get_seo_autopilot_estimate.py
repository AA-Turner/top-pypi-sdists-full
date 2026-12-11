from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_estimate import SeoAutopilotEstimate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    amount_minor: int,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["amount_minor"] = amount_minor

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/seo-autopilot/estimate",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotEstimate | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotEstimate.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotEstimate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
) -> Response[Error | SeoAutopilotEstimate]:
    """What a custom SEO Autopilot monthly budget buys.

     for `amount_minor` (USD minor units, at least $100, whole $10 steps, at most $20,000) the links it
    buys per DR band and the expected delivery, from the MEASURED median vendor prices with our margin
    taken first (`vendor_budget_minor` is what is spent on links). An adult or gambling organisation is
    priced on the sources that accept its niche. `price_minor` / `price_currency` are the amount in
    `currency` by the same conversion the checkout charges. A forecast, never a promise; reads only,
    spends nothing.

    Args:
        amount_minor (int):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotEstimate]
    """

    kwargs = _get_kwargs(
        amount_minor=amount_minor,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
) -> Error | SeoAutopilotEstimate | None:
    """What a custom SEO Autopilot monthly budget buys.

     for `amount_minor` (USD minor units, at least $100, whole $10 steps, at most $20,000) the links it
    buys per DR band and the expected delivery, from the MEASURED median vendor prices with our margin
    taken first (`vendor_budget_minor` is what is spent on links). An adult or gambling organisation is
    priced on the sources that accept its niche. `price_minor` / `price_currency` are the amount in
    `currency` by the same conversion the checkout charges. A forecast, never a promise; reads only,
    spends nothing.

    Args:
        amount_minor (int):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotEstimate
    """

    return sync_detailed(
        client=client,
        amount_minor=amount_minor,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
) -> Response[Error | SeoAutopilotEstimate]:
    """What a custom SEO Autopilot monthly budget buys.

     for `amount_minor` (USD minor units, at least $100, whole $10 steps, at most $20,000) the links it
    buys per DR band and the expected delivery, from the MEASURED median vendor prices with our margin
    taken first (`vendor_budget_minor` is what is spent on links). An adult or gambling organisation is
    priced on the sources that accept its niche. `price_minor` / `price_currency` are the amount in
    `currency` by the same conversion the checkout charges. A forecast, never a promise; reads only,
    spends nothing.

    Args:
        amount_minor (int):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotEstimate]
    """

    kwargs = _get_kwargs(
        amount_minor=amount_minor,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
) -> Error | SeoAutopilotEstimate | None:
    """What a custom SEO Autopilot monthly budget buys.

     for `amount_minor` (USD minor units, at least $100, whole $10 steps, at most $20,000) the links it
    buys per DR band and the expected delivery, from the MEASURED median vendor prices with our margin
    taken first (`vendor_budget_minor` is what is spent on links). An adult or gambling organisation is
    priced on the sources that accept its niche. `price_minor` / `price_currency` are the amount in
    `currency` by the same conversion the checkout charges. A forecast, never a promise; reads only,
    spends nothing.

    Args:
        amount_minor (int):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotEstimate
    """

    return (
        await asyncio_detailed(
            client=client,
            amount_minor=amount_minor,
            currency=currency,
        )
    ).parsed
