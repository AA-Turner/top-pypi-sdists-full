from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.guest_payment_step import GuestPaymentStep
from ...models.public_checkout_pay_body import PublicCheckoutPayBody
from ...types import Response


def _get_kwargs(
    *,
    body: PublicCheckoutPayBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/checkout/pay",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GuestPaymentStep | None:
    if response.status_code == 200:
        response_200 = GuestPaymentStep.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GuestPaymentStep]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCheckoutPayBody,
) -> Response[Error | GuestPaymentStep]:
    """Pay a guest checkout's order, then land signed in. Unauthenticated.

     P1-040. Opens the chosen rail, confirms a card, or captures a PayPal approval for the order a guest
    checkout just placed, through the same money path as the partner pay page: a stored card is never
    charged and no wallet is spent. `save_card` (default true, owner A023) keeps the card for renewals;
    `renew_automatically` false records "pay each period yourself". Once the order is paid, and at most
    30 minutes after the capture, the response carries `sign_in_url` ONCE per person: a single-use,
    120-second sign-in link. The address stays unverified until the buyer opens the confirm mail (verify
    after).

    Args:
        body (PublicCheckoutPayBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPaymentStep]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCheckoutPayBody,
) -> Error | GuestPaymentStep | None:
    """Pay a guest checkout's order, then land signed in. Unauthenticated.

     P1-040. Opens the chosen rail, confirms a card, or captures a PayPal approval for the order a guest
    checkout just placed, through the same money path as the partner pay page: a stored card is never
    charged and no wallet is spent. `save_card` (default true, owner A023) keeps the card for renewals;
    `renew_automatically` false records "pay each period yourself". Once the order is paid, and at most
    30 minutes after the capture, the response carries `sign_in_url` ONCE per person: a single-use,
    120-second sign-in link. The address stays unverified until the buyer opens the confirm mail (verify
    after).

    Args:
        body (PublicCheckoutPayBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPaymentStep
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCheckoutPayBody,
) -> Response[Error | GuestPaymentStep]:
    """Pay a guest checkout's order, then land signed in. Unauthenticated.

     P1-040. Opens the chosen rail, confirms a card, or captures a PayPal approval for the order a guest
    checkout just placed, through the same money path as the partner pay page: a stored card is never
    charged and no wallet is spent. `save_card` (default true, owner A023) keeps the card for renewals;
    `renew_automatically` false records "pay each period yourself". Once the order is paid, and at most
    30 minutes after the capture, the response carries `sign_in_url` ONCE per person: a single-use,
    120-second sign-in link. The address stays unverified until the buyer opens the confirm mail (verify
    after).

    Args:
        body (PublicCheckoutPayBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPaymentStep]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PublicCheckoutPayBody,
) -> Error | GuestPaymentStep | None:
    """Pay a guest checkout's order, then land signed in. Unauthenticated.

     P1-040. Opens the chosen rail, confirms a card, or captures a PayPal approval for the order a guest
    checkout just placed, through the same money path as the partner pay page: a stored card is never
    charged and no wallet is spent. `save_card` (default true, owner A023) keeps the card for renewals;
    `renew_automatically` false records "pay each period yourself". Once the order is paid, and at most
    30 minutes after the capture, the response carries `sign_in_url` ONCE per person: a single-use,
    120-second sign-in link. The address stays unverified until the buyer opens the confirm mail (verify
    after).

    Args:
        body (PublicCheckoutPayBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPaymentStep
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
