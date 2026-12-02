from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_now_payments_renewal_webhook_body import ReceiveNowPaymentsRenewalWebhookBody
from ...models.webhook_ack import WebhookAck
from ...types import Response


def _get_kwargs(
    auto_renew_id: UUID,
    *,
    body: ReceiveNowPaymentsRenewalWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/nowpayments/renewals/{auto_renew_id}".format(
            auto_renew_id=quote(str(auto_renew_id), safe=""),
        ),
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveNowPaymentsRenewalWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed NOWPayments IPN for a crypto auto-renew payment.

     **Unauthenticated by design**, exactly like `/v1/webhooks/nowpayments`: the `x-nowpayments-sig`
    HMAC-SHA512 over the raw body *is* the authentication, verified before the path is used. Each crypto
    auto-renew choice has its own NOWPayments plan whose IPN URL names it — a recurring payment's IPN
    carries no order or subscription id, so the URL is the attribution. A `finished` payment credits the
    fiat amount the plan asked for, once per `payment_id`, and settles an open renewal invoice from that
    credit; anything else (pending, partially paid, another currency, an unknown id) is acknowledged
    with 200 and credits nothing.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveNowPaymentsRenewalWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
    """

    kwargs = _get_kwargs(
        auto_renew_id=auto_renew_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveNowPaymentsRenewalWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed NOWPayments IPN for a crypto auto-renew payment.

     **Unauthenticated by design**, exactly like `/v1/webhooks/nowpayments`: the `x-nowpayments-sig`
    HMAC-SHA512 over the raw body *is* the authentication, verified before the path is used. Each crypto
    auto-renew choice has its own NOWPayments plan whose IPN URL names it — a recurring payment's IPN
    carries no order or subscription id, so the URL is the attribution. A `finished` payment credits the
    fiat amount the plan asked for, once per `payment_id`, and settles an open renewal invoice from that
    credit; anything else (pending, partially paid, another currency, an unknown id) is acknowledged
    with 200 and credits nothing.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveNowPaymentsRenewalWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return sync_detailed(
        auto_renew_id=auto_renew_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveNowPaymentsRenewalWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed NOWPayments IPN for a crypto auto-renew payment.

     **Unauthenticated by design**, exactly like `/v1/webhooks/nowpayments`: the `x-nowpayments-sig`
    HMAC-SHA512 over the raw body *is* the authentication, verified before the path is used. Each crypto
    auto-renew choice has its own NOWPayments plan whose IPN URL names it — a recurring payment's IPN
    carries no order or subscription id, so the URL is the attribution. A `finished` payment credits the
    fiat amount the plan asked for, once per `payment_id`, and settles an open renewal invoice from that
    credit; anything else (pending, partially paid, another currency, an unknown id) is acknowledged
    with 200 and credits nothing.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveNowPaymentsRenewalWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WebhookAck]
    """

    kwargs = _get_kwargs(
        auto_renew_id=auto_renew_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    auto_renew_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveNowPaymentsRenewalWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed NOWPayments IPN for a crypto auto-renew payment.

     **Unauthenticated by design**, exactly like `/v1/webhooks/nowpayments`: the `x-nowpayments-sig`
    HMAC-SHA512 over the raw body *is* the authentication, verified before the path is used. Each crypto
    auto-renew choice has its own NOWPayments plan whose IPN URL names it — a recurring payment's IPN
    carries no order or subscription id, so the URL is the attribution. A `finished` payment credits the
    fiat amount the plan asked for, once per `payment_id`, and settles an open renewal invoice from that
    credit; anything else (pending, partially paid, another currency, an unknown id) is acknowledged
    with 200 and credits nothing.

    Args:
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ReceiveNowPaymentsRenewalWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WebhookAck
    """

    return (
        await asyncio_detailed(
            auto_renew_id=auto_renew_id,
            client=client,
            body=body,
        )
    ).parsed
