from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_pay_pal_webhook_body import ReceivePayPalWebhookBody
from ...models.webhook_ack import WebhookAck
from ...types import Response


def _get_kwargs(
    *,
    body: ReceivePayPalWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/paypal",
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
    body: ReceivePayPalWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed PayPal webhook event.

     **Unauthenticated by design** — PayPal holds no Zinn® credential, so its asymmetric transmission
    signature *is* the authentication, verified server-side against the configured webhook id via
    PayPal's `verify-webhook-signature` API over the raw body + `PAYPAL-*` transmission headers. This is
    the only path that turns a confirmed vaulted payment token into a chargeable mandate
    (`VAULT.PAYMENT-TOKEN.CREATED`) and the only path that settles an async capture
    (`PAYMENT.CAPTURE.COMPLETED`); neither may be asserted by a browser. Replays are expected and
    converge. An event type Zinn® does not handle is acknowledged with 200 (a non-2xx would make PayPal
    retry it).

    Args:
        body (ReceivePayPalWebhookBody):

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
    body: ReceivePayPalWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed PayPal webhook event.

     **Unauthenticated by design** — PayPal holds no Zinn® credential, so its asymmetric transmission
    signature *is* the authentication, verified server-side against the configured webhook id via
    PayPal's `verify-webhook-signature` API over the raw body + `PAYPAL-*` transmission headers. This is
    the only path that turns a confirmed vaulted payment token into a chargeable mandate
    (`VAULT.PAYMENT-TOKEN.CREATED`) and the only path that settles an async capture
    (`PAYMENT.CAPTURE.COMPLETED`); neither may be asserted by a browser. Replays are expected and
    converge. An event type Zinn® does not handle is acknowledged with 200 (a non-2xx would make PayPal
    retry it).

    Args:
        body (ReceivePayPalWebhookBody):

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
    body: ReceivePayPalWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed PayPal webhook event.

     **Unauthenticated by design** — PayPal holds no Zinn® credential, so its asymmetric transmission
    signature *is* the authentication, verified server-side against the configured webhook id via
    PayPal's `verify-webhook-signature` API over the raw body + `PAYPAL-*` transmission headers. This is
    the only path that turns a confirmed vaulted payment token into a chargeable mandate
    (`VAULT.PAYMENT-TOKEN.CREATED`) and the only path that settles an async capture
    (`PAYMENT.CAPTURE.COMPLETED`); neither may be asserted by a browser. Replays are expected and
    converge. An event type Zinn® does not handle is acknowledged with 200 (a non-2xx would make PayPal
    retry it).

    Args:
        body (ReceivePayPalWebhookBody):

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
    body: ReceivePayPalWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed PayPal webhook event.

     **Unauthenticated by design** — PayPal holds no Zinn® credential, so its asymmetric transmission
    signature *is* the authentication, verified server-side against the configured webhook id via
    PayPal's `verify-webhook-signature` API over the raw body + `PAYPAL-*` transmission headers. This is
    the only path that turns a confirmed vaulted payment token into a chargeable mandate
    (`VAULT.PAYMENT-TOKEN.CREATED`) and the only path that settles an async capture
    (`PAYMENT.CAPTURE.COMPLETED`); neither may be asserted by a browser. Replays are expected and
    converge. An event type Zinn® does not handle is acknowledged with 200 (a non-2xx would make PayPal
    retry it).

    Args:
        body (ReceivePayPalWebhookBody):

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
