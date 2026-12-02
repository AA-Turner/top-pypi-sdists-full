from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.payment_config import PaymentConfig
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/payment-config",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> PaymentConfig | None:
    if response.status_code == 200:
        response_200 = PaymentConfig.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[PaymentConfig]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[PaymentConfig]:
    """The publishable key and enabled gateways, for a browser.

     Unauthenticated: the guest checkout funnel has no principal, and everything here is public by
    construction — a Stripe **publishable** key is designed to be embedded in a page, and "which
    gateways are switched on" is visible at checkout anyway.

    This exists so the key is **rotatable from admin**. The dashboard used to read it from
    `VITE_STRIPE_PUBLISHABLE_KEY`, a build-time constant that was set in no build — so every deployed
    dashboard shipped an empty key and could only tell customers card payments were unavailable. A
    build-time value also could not be changed by editing a row, which is what the owner asked for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[PaymentConfig]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> PaymentConfig | None:
    """The publishable key and enabled gateways, for a browser.

     Unauthenticated: the guest checkout funnel has no principal, and everything here is public by
    construction — a Stripe **publishable** key is designed to be embedded in a page, and "which
    gateways are switched on" is visible at checkout anyway.

    This exists so the key is **rotatable from admin**. The dashboard used to read it from
    `VITE_STRIPE_PUBLISHABLE_KEY`, a build-time constant that was set in no build — so every deployed
    dashboard shipped an empty key and could only tell customers card payments were unavailable. A
    build-time value also could not be changed by editing a row, which is what the owner asked for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        PaymentConfig
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[PaymentConfig]:
    """The publishable key and enabled gateways, for a browser.

     Unauthenticated: the guest checkout funnel has no principal, and everything here is public by
    construction — a Stripe **publishable** key is designed to be embedded in a page, and "which
    gateways are switched on" is visible at checkout anyway.

    This exists so the key is **rotatable from admin**. The dashboard used to read it from
    `VITE_STRIPE_PUBLISHABLE_KEY`, a build-time constant that was set in no build — so every deployed
    dashboard shipped an empty key and could only tell customers card payments were unavailable. A
    build-time value also could not be changed by editing a row, which is what the owner asked for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[PaymentConfig]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> PaymentConfig | None:
    """The publishable key and enabled gateways, for a browser.

     Unauthenticated: the guest checkout funnel has no principal, and everything here is public by
    construction — a Stripe **publishable** key is designed to be embedded in a page, and "which
    gateways are switched on" is visible at checkout anyway.

    This exists so the key is **rotatable from admin**. The dashboard used to read it from
    `VITE_STRIPE_PUBLISHABLE_KEY`, a build-time constant that was set in no build — so every deployed
    dashboard shipped an empty key and could only tell customers card payments were unavailable. A
    build-time value also could not be changed by editing a row, which is what the owner asked for.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        PaymentConfig
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
