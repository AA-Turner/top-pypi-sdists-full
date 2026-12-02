from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_form_closed import PaymentFormClosed
from ...models.payment_form_closed_recorded import PaymentFormClosedRecorded
from ...types import Response


def _get_kwargs(
    *,
    body: PaymentFormClosed,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/payment-methods/form-closures",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentFormClosedRecorded | None:
    if response.status_code == 202:
        response_202 = PaymentFormClosedRecorded.from_dict(response.json())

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
) -> Response[Error | PaymentFormClosedRecorded]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentFormClosed,
) -> Response[Error | PaymentFormClosedRecorded]:
    """Report that the customer closed the add-a-payment-method form.

     The customer closed the payment form, and whether they ever pressed Save. A form closed with nothing
    submitted leaves the gateway's setup in the same state as a form that silently broke, so only the
    browser can tell the two apart. When a card-required trial funnel is open for the organization it is
    told, and a close with nothing submitted is recorded as the outcome `closed_card_form` instead of
    alerting the operator with "card stuck". A form that broke in the browser is reported separately
    (`reportPaymentFormFailure`). Requires `billing.payment.manage` in the target organization. Nothing
    is charged or stored.

    Args:
        body (PaymentFormClosed): The customer closed the add-a-payment-method form.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentFormClosedRecorded]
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
    body: PaymentFormClosed,
) -> Error | PaymentFormClosedRecorded | None:
    """Report that the customer closed the add-a-payment-method form.

     The customer closed the payment form, and whether they ever pressed Save. A form closed with nothing
    submitted leaves the gateway's setup in the same state as a form that silently broke, so only the
    browser can tell the two apart. When a card-required trial funnel is open for the organization it is
    told, and a close with nothing submitted is recorded as the outcome `closed_card_form` instead of
    alerting the operator with "card stuck". A form that broke in the browser is reported separately
    (`reportPaymentFormFailure`). Requires `billing.payment.manage` in the target organization. Nothing
    is charged or stored.

    Args:
        body (PaymentFormClosed): The customer closed the add-a-payment-method form.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentFormClosedRecorded
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentFormClosed,
) -> Response[Error | PaymentFormClosedRecorded]:
    """Report that the customer closed the add-a-payment-method form.

     The customer closed the payment form, and whether they ever pressed Save. A form closed with nothing
    submitted leaves the gateway's setup in the same state as a form that silently broke, so only the
    browser can tell the two apart. When a card-required trial funnel is open for the organization it is
    told, and a close with nothing submitted is recorded as the outcome `closed_card_form` instead of
    alerting the operator with "card stuck". A form that broke in the browser is reported separately
    (`reportPaymentFormFailure`). Requires `billing.payment.manage` in the target organization. Nothing
    is charged or stored.

    Args:
        body (PaymentFormClosed): The customer closed the add-a-payment-method form.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentFormClosedRecorded]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentFormClosed,
) -> Error | PaymentFormClosedRecorded | None:
    """Report that the customer closed the add-a-payment-method form.

     The customer closed the payment form, and whether they ever pressed Save. A form closed with nothing
    submitted leaves the gateway's setup in the same state as a form that silently broke, so only the
    browser can tell the two apart. When a card-required trial funnel is open for the organization it is
    told, and a close with nothing submitted is recorded as the outcome `closed_card_form` instead of
    alerting the operator with "card stuck". A form that broke in the browser is reported separately
    (`reportPaymentFormFailure`). Requires `billing.payment.manage` in the target organization. Nothing
    is charged or stored.

    Args:
        body (PaymentFormClosed): The customer closed the add-a-payment-method form.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentFormClosedRecorded
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
