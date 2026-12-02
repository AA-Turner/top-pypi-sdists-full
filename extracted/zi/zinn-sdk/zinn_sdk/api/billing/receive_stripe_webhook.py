from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_stripe_webhook_body import ReceiveStripeWebhookBody
from ...models.webhook_ack import WebhookAck
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveStripeWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/stripe",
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
    body: ReceiveStripeWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed Stripe webhook event.

     **Unauthenticated by design** — Stripe holds no Zinn® credential, so the `Stripe-Signature` HMAC
    over the raw request body *is* the authentication. This is the only path that turns a confirmed
    SetupIntent into a chargeable mandate, and the only path that captures an async or SCA payment;
    neither may be asserted by a browser. Replays are expected and converge. An event type Zinn® does
    not handle is acknowledged with 200 (a non-2xx would make Stripe retry it for days). A Stripe TEST-
    mode event (signed with the test endpoint's secret, `livemode: false`) arriving at a live engine is
    acknowledged with `{"status": "ignored", "mode": "test"}` and changes nothing: no dedupe row, no
    handler, no live record.

    Args:
        body (ReceiveStripeWebhookBody):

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
    body: ReceiveStripeWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed Stripe webhook event.

     **Unauthenticated by design** — Stripe holds no Zinn® credential, so the `Stripe-Signature` HMAC
    over the raw request body *is* the authentication. This is the only path that turns a confirmed
    SetupIntent into a chargeable mandate, and the only path that captures an async or SCA payment;
    neither may be asserted by a browser. Replays are expected and converge. An event type Zinn® does
    not handle is acknowledged with 200 (a non-2xx would make Stripe retry it for days). A Stripe TEST-
    mode event (signed with the test endpoint's secret, `livemode: false`) arriving at a live engine is
    acknowledged with `{"status": "ignored", "mode": "test"}` and changes nothing: no dedupe row, no
    handler, no live record.

    Args:
        body (ReceiveStripeWebhookBody):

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
    body: ReceiveStripeWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed Stripe webhook event.

     **Unauthenticated by design** — Stripe holds no Zinn® credential, so the `Stripe-Signature` HMAC
    over the raw request body *is* the authentication. This is the only path that turns a confirmed
    SetupIntent into a chargeable mandate, and the only path that captures an async or SCA payment;
    neither may be asserted by a browser. Replays are expected and converge. An event type Zinn® does
    not handle is acknowledged with 200 (a non-2xx would make Stripe retry it for days). A Stripe TEST-
    mode event (signed with the test endpoint's secret, `livemode: false`) arriving at a live engine is
    acknowledged with `{"status": "ignored", "mode": "test"}` and changes nothing: no dedupe row, no
    handler, no live record.

    Args:
        body (ReceiveStripeWebhookBody):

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
    body: ReceiveStripeWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed Stripe webhook event.

     **Unauthenticated by design** — Stripe holds no Zinn® credential, so the `Stripe-Signature` HMAC
    over the raw request body *is* the authentication. This is the only path that turns a confirmed
    SetupIntent into a chargeable mandate, and the only path that captures an async or SCA payment;
    neither may be asserted by a browser. Replays are expected and converge. An event type Zinn® does
    not handle is acknowledged with 200 (a non-2xx would make Stripe retry it for days). A Stripe TEST-
    mode event (signed with the test endpoint's secret, `livemode: false`) arriving at a live engine is
    acknowledged with `{"status": "ignored", "mode": "test"}` and changes nothing: no dedupe row, no
    handler, no live record.

    Args:
        body (ReceiveStripeWebhookBody):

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
