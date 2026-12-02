from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_method import PaymentMethod
from ...models.stripe_mandate_confirm_request import StripeMandateConfirmRequest
from ...types import Response


def _get_kwargs(
    *,
    body: StripeMandateConfirmRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/payment-methods/stripe/confirm",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PaymentMethod | None:
    if response.status_code == 201:
        response_201 = PaymentMethod.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PaymentMethod]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StripeMandateConfirmRequest,
) -> Response[Error | PaymentMethod]:
    """Save a confirmed card now, without waiting for Stripe's webhook.

     Re-reads the SetupIntent from **Stripe** and stores the mandate it confirmed. The browser only names
    the intent: an intent that has not succeeded, that belongs to another organization, or that was
    opened on a public door is refused with a 422 and nothing is stored.

    Idempotent, and it deliberately races Stripe's `setup_intent.succeeded` webhook: whichever arrives
    first writes the mandate and the other converges on it. The dashboard calls it when its wait for the
    webhook runs out, so a lost or late webhook still saves the card while the customer is on the page.

    Args:
        body (StripeMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethod]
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
    body: StripeMandateConfirmRequest,
) -> Error | PaymentMethod | None:
    """Save a confirmed card now, without waiting for Stripe's webhook.

     Re-reads the SetupIntent from **Stripe** and stores the mandate it confirmed. The browser only names
    the intent: an intent that has not succeeded, that belongs to another organization, or that was
    opened on a public door is refused with a 422 and nothing is stored.

    Idempotent, and it deliberately races Stripe's `setup_intent.succeeded` webhook: whichever arrives
    first writes the mandate and the other converges on it. The dashboard calls it when its wait for the
    webhook runs out, so a lost or late webhook still saves the card while the customer is on the page.

    Args:
        body (StripeMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethod
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StripeMandateConfirmRequest,
) -> Response[Error | PaymentMethod]:
    """Save a confirmed card now, without waiting for Stripe's webhook.

     Re-reads the SetupIntent from **Stripe** and stores the mandate it confirmed. The browser only names
    the intent: an intent that has not succeeded, that belongs to another organization, or that was
    opened on a public door is refused with a 422 and nothing is stored.

    Idempotent, and it deliberately races Stripe's `setup_intent.succeeded` webhook: whichever arrives
    first writes the mandate and the other converges on it. The dashboard calls it when its wait for the
    webhook runs out, so a lost or late webhook still saves the card while the customer is on the page.

    Args:
        body (StripeMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentMethod]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StripeMandateConfirmRequest,
) -> Error | PaymentMethod | None:
    """Save a confirmed card now, without waiting for Stripe's webhook.

     Re-reads the SetupIntent from **Stripe** and stores the mandate it confirmed. The browser only names
    the intent: an intent that has not succeeded, that belongs to another organization, or that was
    opened on a public door is refused with a 422 and nothing is stored.

    Idempotent, and it deliberately races Stripe's `setup_intent.succeeded` webhook: whichever arrives
    first writes the mandate and the other converges on it. The dashboard calls it when its wait for the
    webhook runs out, so a lost or late webhook still saves the card while the customer is on the page.

    Args:
        body (StripeMandateConfirmRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentMethod
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
