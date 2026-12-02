from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_now_payments_webhook_body import ReceiveNowPaymentsWebhookBody
from ...models.webhook_ack import WebhookAck
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveNowPaymentsWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/nowpayments",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WebhookAck | None:
    if response.status_code == 200:
        response_200 = WebhookAck.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | WebhookAck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveNowPaymentsWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed NOWPayments IPN.

     **Unauthenticated by design** — NOWPayments holds no Zinn® credential, so the `x-nowpayments-sig`
    HMAC-SHA512 over the raw request body *is* the authentication. Crypto holds no mandate, so this path
    only ever **confirms an async (invoice-ahead) payment** (ADR 0011 §6) — it never creates a
    chargeable mandate. The tenant is recovered from the `order_id` Zinn® packed on the outbound
    invoice, since the IPN carries no principal. Replays are expected and converge; a status Zinn® does
    not act on (still pending, or terminally failed) is acknowledged with 200 (a non-2xx would make
    NOWPayments retry it for days). An `expired` invoice on a checkout order arms the customer's one-
    hour payment-help e-mail (`order.payment_help`, sent only if nothing is paid by then); the order's
    state is not changed.

    Args:
        body (ReceiveNowPaymentsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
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
    body: ReceiveNowPaymentsWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed NOWPayments IPN.

     **Unauthenticated by design** — NOWPayments holds no Zinn® credential, so the `x-nowpayments-sig`
    HMAC-SHA512 over the raw request body *is* the authentication. Crypto holds no mandate, so this path
    only ever **confirms an async (invoice-ahead) payment** (ADR 0011 §6) — it never creates a
    chargeable mandate. The tenant is recovered from the `order_id` Zinn® packed on the outbound
    invoice, since the IPN carries no principal. Replays are expected and converge; a status Zinn® does
    not act on (still pending, or terminally failed) is acknowledged with 200 (a non-2xx would make
    NOWPayments retry it for days). An `expired` invoice on a checkout order arms the customer's one-
    hour payment-help e-mail (`order.payment_help`, sent only if nothing is paid by then); the order's
    state is not changed.

    Args:
        body (ReceiveNowPaymentsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveNowPaymentsWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed NOWPayments IPN.

     **Unauthenticated by design** — NOWPayments holds no Zinn® credential, so the `x-nowpayments-sig`
    HMAC-SHA512 over the raw request body *is* the authentication. Crypto holds no mandate, so this path
    only ever **confirms an async (invoice-ahead) payment** (ADR 0011 §6) — it never creates a
    chargeable mandate. The tenant is recovered from the `order_id` Zinn® packed on the outbound
    invoice, since the IPN carries no principal. Replays are expected and converge; a status Zinn® does
    not act on (still pending, or terminally failed) is acknowledged with 200 (a non-2xx would make
    NOWPayments retry it for days). An `expired` invoice on a checkout order arms the customer's one-
    hour payment-help e-mail (`order.payment_help`, sent only if nothing is paid by then); the order's
    state is not changed.

    Args:
        body (ReceiveNowPaymentsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveNowPaymentsWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed NOWPayments IPN.

     **Unauthenticated by design** — NOWPayments holds no Zinn® credential, so the `x-nowpayments-sig`
    HMAC-SHA512 over the raw request body *is* the authentication. Crypto holds no mandate, so this path
    only ever **confirms an async (invoice-ahead) payment** (ADR 0011 §6) — it never creates a
    chargeable mandate. The tenant is recovered from the `order_id` Zinn® packed on the outbound
    invoice, since the IPN carries no principal. Replays are expected and converge; a status Zinn® does
    not act on (still pending, or terminally failed) is acknowledged with 200 (a non-2xx would make
    NOWPayments retry it for days). An `expired` invoice on a checkout order arms the customer's one-
    hour payment-help e-mail (`order.payment_help`, sent only if nothing is paid by then); the order's
    state is not changed.

    Args:
        body (ReceiveNowPaymentsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
