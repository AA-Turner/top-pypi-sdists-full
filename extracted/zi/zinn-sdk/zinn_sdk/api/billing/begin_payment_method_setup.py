from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_method_setup import PaymentMethodSetup
from ...models.payment_method_setup_request import PaymentMethodSetupRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/payment-methods",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentMethodSetup | None:
    if response.status_code == 201:
        response_201 = PaymentMethodSetup.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PaymentMethodSetup]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Response[Error | PaymentMethodSetup]:
    """Begin adding a payment method (on-session).

     Opens a gateway SetupIntent and returns its short-lived `client_secret` for the browser SDK to
    confirm, completing 3-D Secure there. **No payment method is created by this call** — a mandate is
    consent, and the row is written only when the gateway confirms it on its webhook (ADR 0011 §3).
    Requires `billing.payment.manage` in the target organization.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethodSetup]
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
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Error | PaymentMethodSetup | None:
    """Begin adding a payment method (on-session).

     Opens a gateway SetupIntent and returns its short-lived `client_secret` for the browser SDK to
    confirm, completing 3-D Secure there. **No payment method is created by this call** — a mandate is
    consent, and the row is written only when the gateway confirms it on its webhook (ADR 0011 §3).
    Requires `billing.payment.manage` in the target organization.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethodSetup
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Response[Error | PaymentMethodSetup]:
    """Begin adding a payment method (on-session).

     Opens a gateway SetupIntent and returns its short-lived `client_secret` for the browser SDK to
    confirm, completing 3-D Secure there. **No payment method is created by this call** — a mandate is
    consent, and the row is written only when the gateway confirms it on its webhook (ADR 0011 §3).
    Requires `billing.payment.manage` in the target organization.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethodSetup]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Error | PaymentMethodSetup | None:
    """Begin adding a payment method (on-session).

     Opens a gateway SetupIntent and returns its short-lived `client_secret` for the browser SDK to
    confirm, completing 3-D Secure there. **No payment method is created by this call** — a mandate is
    consent, and the row is written only when the gateway confirms it on its webhook (ADR 0011 §3).
    Requires `billing.payment.manage` in the target organization.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethodSetup
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
