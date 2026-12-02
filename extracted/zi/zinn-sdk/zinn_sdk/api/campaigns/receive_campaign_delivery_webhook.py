from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_campaign_delivery_webhook_body import ReceiveCampaignDeliveryWebhookBody
from ...models.webhook_ack import WebhookAck
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveCampaignDeliveryWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/campaign-events",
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
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignDeliveryWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed delivery event from the e-mail provider.

     **Unauthenticated by design** — the provider holds no Zinn® credential, so the HMAC over the raw
    request body *is* the authentication, exactly as for the Stripe path above. This is what moves a
    campaign delivery from *sent* to *delivered*, *bounced* or *complained*, and what feeds the
    suppression list. Redelivery is the normal case and every transition is monotonic, so a replay is a
    no-op rather than a row moved backwards. An event type Zinn® does not handle is acknowledged with
    200, because a 4xx would only buy a retry storm for an event nobody was going to act on.

    ⛔ With **no configured secret this endpoint answers 503 and processes nothing.** Accepting unsigned
    events "until it is configured" would be an unauthenticated write path into the delivery table and
    the suppression list — i.e. anybody on the internet could suppress a competitor's entire customer
    base.

    Args:
        body (ReceiveCampaignDeliveryWebhookBody):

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
    body: ReceiveCampaignDeliveryWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed delivery event from the e-mail provider.

     **Unauthenticated by design** — the provider holds no Zinn® credential, so the HMAC over the raw
    request body *is* the authentication, exactly as for the Stripe path above. This is what moves a
    campaign delivery from *sent* to *delivered*, *bounced* or *complained*, and what feeds the
    suppression list. Redelivery is the normal case and every transition is monotonic, so a replay is a
    no-op rather than a row moved backwards. An event type Zinn® does not handle is acknowledged with
    200, because a 4xx would only buy a retry storm for an event nobody was going to act on.

    ⛔ With **no configured secret this endpoint answers 503 and processes nothing.** Accepting unsigned
    events "until it is configured" would be an unauthenticated write path into the delivery table and
    the suppression list — i.e. anybody on the internet could suppress a competitor's entire customer
    base.

    Args:
        body (ReceiveCampaignDeliveryWebhookBody):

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
    body: ReceiveCampaignDeliveryWebhookBody,
) -> Response[Error | WebhookAck]:
    """Ingest a signed delivery event from the e-mail provider.

     **Unauthenticated by design** — the provider holds no Zinn® credential, so the HMAC over the raw
    request body *is* the authentication, exactly as for the Stripe path above. This is what moves a
    campaign delivery from *sent* to *delivered*, *bounced* or *complained*, and what feeds the
    suppression list. Redelivery is the normal case and every transition is monotonic, so a replay is a
    no-op rather than a row moved backwards. An event type Zinn® does not handle is acknowledged with
    200, because a 4xx would only buy a retry storm for an event nobody was going to act on.

    ⛔ With **no configured secret this endpoint answers 503 and processes nothing.** Accepting unsigned
    events "until it is configured" would be an unauthenticated write path into the delivery table and
    the suppression list — i.e. anybody on the internet could suppress a competitor's entire customer
    base.

    Args:
        body (ReceiveCampaignDeliveryWebhookBody):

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
    body: ReceiveCampaignDeliveryWebhookBody,
) -> Error | WebhookAck | None:
    """Ingest a signed delivery event from the e-mail provider.

     **Unauthenticated by design** — the provider holds no Zinn® credential, so the HMAC over the raw
    request body *is* the authentication, exactly as for the Stripe path above. This is what moves a
    campaign delivery from *sent* to *delivered*, *bounced* or *complained*, and what feeds the
    suppression list. Redelivery is the normal case and every transition is monotonic, so a replay is a
    no-op rather than a row moved backwards. An event type Zinn® does not handle is acknowledged with
    200, because a 4xx would only buy a retry storm for an event nobody was going to act on.

    ⛔ With **no configured secret this endpoint answers 503 and processes nothing.** Accepting unsigned
    events "until it is configured" would be an unauthenticated write path into the delivery table and
    the suppression list — i.e. anybody on the internet could suppress a competitor's entire customer
    base.

    Args:
        body (ReceiveCampaignDeliveryWebhookBody):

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
