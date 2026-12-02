from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_campaigns_whatsapp_webhook_body import ReceiveCampaignsWhatsappWebhookBody
from ...models.receive_campaigns_whatsapp_webhook_response_200 import ReceiveCampaignsWhatsappWebhookResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ReceiveCampaignsWhatsappWebhookBody,
    x_hub_signature_256: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_hub_signature_256, Unset):
        headers["X-Hub-Signature-256"] = str(x_hub_signature_256)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/campaigns/whatsapp",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveCampaignsWhatsappWebhookResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveCampaignsWhatsappWebhookResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveCampaignsWhatsappWebhookResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignsWhatsappWebhookBody,
    x_hub_signature_256: str | Unset = UNSET,
) -> Response[Any | ReceiveCampaignsWhatsappWebhookResponse200]:
    """WhatsApp delivery receipts and STOP replies from Meta.

     **Unauthenticated by design**: `X-Hub-Signature-256` (`sha256=` + the HMAC-SHA256 of the raw body
    under the secret of one of our Meta apps) is the authentication — `401` when it is missing or does
    not verify, `503` while no app secret is configured (never accepted unverified). A verified body is
    queued for a background run and acknowledged at once; `503` when it cannot be queued (Meta retries).
    The run records each `statuses[]` entry on the paid WhatsApp message with that id (`delivered` or
    `read`, both recorded as delivered, or `failed` with Meta's error code; the first receipt stands, so
    a redelivery is a no-op); a `failed` with code `131050` (the person stopped marketing messages in
    WhatsApp) opts the number out. A `messages[]` entry whose whole text or quick-reply button is a STOP
    word (STOP, UNSUBSCRIBE, "Stop promotions", ...) opts the number out of WhatsApp for the account
    whose connected number it reached (for our own number, every account holding it as a contact); START
    removes a reply opt-out. Every later WhatsApp send to that number is refused as `suppressed`.

    Args:
        x_hub_signature_256 (str | Unset):
        body (ReceiveCampaignsWhatsappWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveCampaignsWhatsappWebhookResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_hub_signature_256=x_hub_signature_256,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignsWhatsappWebhookBody,
    x_hub_signature_256: str | Unset = UNSET,
) -> Any | ReceiveCampaignsWhatsappWebhookResponse200 | None:
    """WhatsApp delivery receipts and STOP replies from Meta.

     **Unauthenticated by design**: `X-Hub-Signature-256` (`sha256=` + the HMAC-SHA256 of the raw body
    under the secret of one of our Meta apps) is the authentication — `401` when it is missing or does
    not verify, `503` while no app secret is configured (never accepted unverified). A verified body is
    queued for a background run and acknowledged at once; `503` when it cannot be queued (Meta retries).
    The run records each `statuses[]` entry on the paid WhatsApp message with that id (`delivered` or
    `read`, both recorded as delivered, or `failed` with Meta's error code; the first receipt stands, so
    a redelivery is a no-op); a `failed` with code `131050` (the person stopped marketing messages in
    WhatsApp) opts the number out. A `messages[]` entry whose whole text or quick-reply button is a STOP
    word (STOP, UNSUBSCRIBE, "Stop promotions", ...) opts the number out of WhatsApp for the account
    whose connected number it reached (for our own number, every account holding it as a contact); START
    removes a reply opt-out. Every later WhatsApp send to that number is refused as `suppressed`.

    Args:
        x_hub_signature_256 (str | Unset):
        body (ReceiveCampaignsWhatsappWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveCampaignsWhatsappWebhookResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        x_hub_signature_256=x_hub_signature_256,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignsWhatsappWebhookBody,
    x_hub_signature_256: str | Unset = UNSET,
) -> Response[Any | ReceiveCampaignsWhatsappWebhookResponse200]:
    """WhatsApp delivery receipts and STOP replies from Meta.

     **Unauthenticated by design**: `X-Hub-Signature-256` (`sha256=` + the HMAC-SHA256 of the raw body
    under the secret of one of our Meta apps) is the authentication — `401` when it is missing or does
    not verify, `503` while no app secret is configured (never accepted unverified). A verified body is
    queued for a background run and acknowledged at once; `503` when it cannot be queued (Meta retries).
    The run records each `statuses[]` entry on the paid WhatsApp message with that id (`delivered` or
    `read`, both recorded as delivered, or `failed` with Meta's error code; the first receipt stands, so
    a redelivery is a no-op); a `failed` with code `131050` (the person stopped marketing messages in
    WhatsApp) opts the number out. A `messages[]` entry whose whole text or quick-reply button is a STOP
    word (STOP, UNSUBSCRIBE, "Stop promotions", ...) opts the number out of WhatsApp for the account
    whose connected number it reached (for our own number, every account holding it as a contact); START
    removes a reply opt-out. Every later WhatsApp send to that number is refused as `suppressed`.

    Args:
        x_hub_signature_256 (str | Unset):
        body (ReceiveCampaignsWhatsappWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveCampaignsWhatsappWebhookResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_hub_signature_256=x_hub_signature_256,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignsWhatsappWebhookBody,
    x_hub_signature_256: str | Unset = UNSET,
) -> Any | ReceiveCampaignsWhatsappWebhookResponse200 | None:
    """WhatsApp delivery receipts and STOP replies from Meta.

     **Unauthenticated by design**: `X-Hub-Signature-256` (`sha256=` + the HMAC-SHA256 of the raw body
    under the secret of one of our Meta apps) is the authentication — `401` when it is missing or does
    not verify, `503` while no app secret is configured (never accepted unverified). A verified body is
    queued for a background run and acknowledged at once; `503` when it cannot be queued (Meta retries).
    The run records each `statuses[]` entry on the paid WhatsApp message with that id (`delivered` or
    `read`, both recorded as delivered, or `failed` with Meta's error code; the first receipt stands, so
    a redelivery is a no-op); a `failed` with code `131050` (the person stopped marketing messages in
    WhatsApp) opts the number out. A `messages[]` entry whose whole text or quick-reply button is a STOP
    word (STOP, UNSUBSCRIBE, "Stop promotions", ...) opts the number out of WhatsApp for the account
    whose connected number it reached (for our own number, every account holding it as a contact); START
    removes a reply opt-out. Every later WhatsApp send to that number is refused as `suppressed`.

    Args:
        x_hub_signature_256 (str | Unset):
        body (ReceiveCampaignsWhatsappWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveCampaignsWhatsappWebhookResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_hub_signature_256=x_hub_signature_256,
        )
    ).parsed
