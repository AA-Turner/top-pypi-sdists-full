from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_form_failure import PaymentFormFailure
from ...models.payment_form_failure_recorded import PaymentFormFailureRecorded
from ...types import Response


def _get_kwargs(
    *,
    body: PaymentFormFailure,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/payment-methods/form-failures",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentFormFailureRecorded | None:
    if response.status_code == 202:
        response_202 = PaymentFormFailureRecorded.from_dict(response.json())

        return response_202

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
) -> Response[Error | PaymentFormFailureRecorded]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentFormFailure,
) -> Response[Error | PaymentFormFailureRecorded]:
    """Report that the add-a-payment-method form failed in the browser.

     The browser half of the payment form failed — the vendor's script did not load, the form did not
    mount, or saving broke for a reason that is not the customer's — so nothing reached the gateway and
    the engine would otherwise never know. The customer is already shown a translated error with a
    retry; this records the failure (log + `zinn_payment_form_failures_total`) and, when a card-required
    trial funnel is open for the organization, tells it, so the operator alert names the cause instead
    of reporting a silent "card stuck". Requires `billing.payment.manage` in the target organization.
    Nothing is charged or stored.

    Args:
        body (PaymentFormFailure): What broke in the customer's browser on the add-a-payment-
            method form. `reason` is the SDK's own short message (for example `Failed to load
            Stripe.js`), never card data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentFormFailureRecorded]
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
    body: PaymentFormFailure,
) -> Error | PaymentFormFailureRecorded | None:
    """Report that the add-a-payment-method form failed in the browser.

     The browser half of the payment form failed — the vendor's script did not load, the form did not
    mount, or saving broke for a reason that is not the customer's — so nothing reached the gateway and
    the engine would otherwise never know. The customer is already shown a translated error with a
    retry; this records the failure (log + `zinn_payment_form_failures_total`) and, when a card-required
    trial funnel is open for the organization, tells it, so the operator alert names the cause instead
    of reporting a silent "card stuck". Requires `billing.payment.manage` in the target organization.
    Nothing is charged or stored.

    Args:
        body (PaymentFormFailure): What broke in the customer's browser on the add-a-payment-
            method form. `reason` is the SDK's own short message (for example `Failed to load
            Stripe.js`), never card data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentFormFailureRecorded
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentFormFailure,
) -> Response[Error | PaymentFormFailureRecorded]:
    """Report that the add-a-payment-method form failed in the browser.

     The browser half of the payment form failed — the vendor's script did not load, the form did not
    mount, or saving broke for a reason that is not the customer's — so nothing reached the gateway and
    the engine would otherwise never know. The customer is already shown a translated error with a
    retry; this records the failure (log + `zinn_payment_form_failures_total`) and, when a card-required
    trial funnel is open for the organization, tells it, so the operator alert names the cause instead
    of reporting a silent "card stuck". Requires `billing.payment.manage` in the target organization.
    Nothing is charged or stored.

    Args:
        body (PaymentFormFailure): What broke in the customer's browser on the add-a-payment-
            method form. `reason` is the SDK's own short message (for example `Failed to load
            Stripe.js`), never card data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentFormFailureRecorded]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentFormFailure,
) -> Error | PaymentFormFailureRecorded | None:
    """Report that the add-a-payment-method form failed in the browser.

     The browser half of the payment form failed — the vendor's script did not load, the form did not
    mount, or saving broke for a reason that is not the customer's — so nothing reached the gateway and
    the engine would otherwise never know. The customer is already shown a translated error with a
    retry; this records the failure (log + `zinn_payment_form_failures_total`) and, when a card-required
    trial funnel is open for the organization, tells it, so the operator alert names the cause instead
    of reporting a silent "card stuck". Requires `billing.payment.manage` in the target organization.
    Nothing is charged or stored.

    Args:
        body (PaymentFormFailure): What broke in the customer's browser on the add-a-payment-
            method form. `reason` is the SDK's own short message (for example `Failed to load
            Stripe.js`), never card data.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentFormFailureRecorded
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
