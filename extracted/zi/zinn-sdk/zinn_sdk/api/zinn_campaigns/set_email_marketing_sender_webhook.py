from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_email_marketing_sender_webhook_body import SetEmailMarketingSenderWebhookBody
from ...models.set_email_marketing_sender_webhook_response_200 import SetEmailMarketingSenderWebhookResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sender_id: UUID,
    *,
    body: SetEmailMarketingSenderWebhookBody,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/email-marketing/senders/{sender_id}/webhook".format(
            sender_id=quote(str(sender_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetEmailMarketingSenderWebhookResponse200 | None:
    if response.status_code == 200:
        response_200 = SetEmailMarketingSenderWebhookResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SetEmailMarketingSenderWebhookResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetEmailMarketingSenderWebhookBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SetEmailMarketingSenderWebhookResponse200]:
    """Set up delivery events from your e-mail provider for this connection.

     Gated on `email_marketing.manage`. The connection's provider decides the `scheme`: `svix` (Resend,
    `whsec_…` signing secret) and `mailgun_hmac` (Mailgun HTTP webhook signing key) need
    `signing_secret`, kept in the secret store and never returned; `url_token` and `sns` (Amazon SES
    through SNS, which the endpoint confirms itself) need nothing: a token is minted and returned once,
    inside `webhook_url` as `?t=`, and calling this again replaces it. Point the provider's delivered,
    bounced and complained events at the returned `webhook_url`. A mailbox connection or a provider with
    no event webhook is refused (`refusal.campaigns.webhookNone`); a missing or malformed secret is
    `refusal.campaigns.webhookSecret` (`refusal.campaigns.webhookKey` for Mailgun).

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSenderWebhookBody): `signing_secret` is required for the `svix` and
            `mailgun_hmac` schemes and ignored for the others.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetEmailMarketingSenderWebhookResponse200]
    """

    kwargs = _get_kwargs(
        sender_id=sender_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetEmailMarketingSenderWebhookBody,
    org_id: UUID | Unset = UNSET,
) -> Error | SetEmailMarketingSenderWebhookResponse200 | None:
    """Set up delivery events from your e-mail provider for this connection.

     Gated on `email_marketing.manage`. The connection's provider decides the `scheme`: `svix` (Resend,
    `whsec_…` signing secret) and `mailgun_hmac` (Mailgun HTTP webhook signing key) need
    `signing_secret`, kept in the secret store and never returned; `url_token` and `sns` (Amazon SES
    through SNS, which the endpoint confirms itself) need nothing: a token is minted and returned once,
    inside `webhook_url` as `?t=`, and calling this again replaces it. Point the provider's delivered,
    bounced and complained events at the returned `webhook_url`. A mailbox connection or a provider with
    no event webhook is refused (`refusal.campaigns.webhookNone`); a missing or malformed secret is
    `refusal.campaigns.webhookSecret` (`refusal.campaigns.webhookKey` for Mailgun).

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSenderWebhookBody): `signing_secret` is required for the `svix` and
            `mailgun_hmac` schemes and ignored for the others.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetEmailMarketingSenderWebhookResponse200
    """

    return sync_detailed(
        sender_id=sender_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetEmailMarketingSenderWebhookBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SetEmailMarketingSenderWebhookResponse200]:
    """Set up delivery events from your e-mail provider for this connection.

     Gated on `email_marketing.manage`. The connection's provider decides the `scheme`: `svix` (Resend,
    `whsec_…` signing secret) and `mailgun_hmac` (Mailgun HTTP webhook signing key) need
    `signing_secret`, kept in the secret store and never returned; `url_token` and `sns` (Amazon SES
    through SNS, which the endpoint confirms itself) need nothing: a token is minted and returned once,
    inside `webhook_url` as `?t=`, and calling this again replaces it. Point the provider's delivered,
    bounced and complained events at the returned `webhook_url`. A mailbox connection or a provider with
    no event webhook is refused (`refusal.campaigns.webhookNone`); a missing or malformed secret is
    `refusal.campaigns.webhookSecret` (`refusal.campaigns.webhookKey` for Mailgun).

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSenderWebhookBody): `signing_secret` is required for the `svix` and
            `mailgun_hmac` schemes and ignored for the others.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetEmailMarketingSenderWebhookResponse200]
    """

    kwargs = _get_kwargs(
        sender_id=sender_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sender_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetEmailMarketingSenderWebhookBody,
    org_id: UUID | Unset = UNSET,
) -> Error | SetEmailMarketingSenderWebhookResponse200 | None:
    """Set up delivery events from your e-mail provider for this connection.

     Gated on `email_marketing.manage`. The connection's provider decides the `scheme`: `svix` (Resend,
    `whsec_…` signing secret) and `mailgun_hmac` (Mailgun HTTP webhook signing key) need
    `signing_secret`, kept in the secret store and never returned; `url_token` and `sns` (Amazon SES
    through SNS, which the endpoint confirms itself) need nothing: a token is minted and returned once,
    inside `webhook_url` as `?t=`, and calling this again replaces it. Point the provider's delivered,
    bounced and complained events at the returned `webhook_url`. A mailbox connection or a provider with
    no event webhook is refused (`refusal.campaigns.webhookNone`); a missing or malformed secret is
    `refusal.campaigns.webhookSecret` (`refusal.campaigns.webhookKey` for Mailgun).

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetEmailMarketingSenderWebhookBody): `signing_secret` is required for the `svix` and
            `mailgun_hmac` schemes and ignored for the others.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetEmailMarketingSenderWebhookResponse200
    """

    return (
        await asyncio_detailed(
            sender_id=sender_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
