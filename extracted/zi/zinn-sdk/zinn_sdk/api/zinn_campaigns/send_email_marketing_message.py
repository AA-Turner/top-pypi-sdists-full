from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_message import EmailMarketingMessage
from ...models.error import Error
from ...models.send_email_marketing_message_body import SendEmailMarketingMessageBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    contact_id: UUID,
    *,
    body: SendEmailMarketingMessageBody,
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
        "method": "post",
        "url": "/v1/email-marketing/contacts/{contact_id}/messages".format(
            contact_id=quote(str(contact_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingMessage | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingMessage.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingMessage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingMessage | Error]:
    """Send one SMS or WhatsApp message to one contact.

     Gated on `email_marketing.manage`. `channel: whatsapp` sends a Meta-approved `template` (with
    `template_language` and up to 20 `template_params`) from the organisation's OWN WhatsApp Business
    account; it costs 0 Zinn® credit (Meta bills that account) and still checks good standing, WhatsApp
    consent and the WhatsApp spike pause. A missing or malformed template is refused with
    `CAMPAIGNS_TEMPLATE_REQUIRED` (400) before anything else; no own account is
    `CAMPAIGNS_OWN_SENDER_REQUIRED` (409). An SMS is paid from the Zinn® credit balance. Every guard
    runs before the provider is called: the line and SMS switches, the account's good standing, the
    contact's SMS consent, this organisation's spike pause, an open country, and the credit — the price
    (parts x the country's price per part) is debited BEFORE sending and returned if the network refuses
    the message. Refusals carry a `refusal.campaigns.channel*` key: `CAMPAIGNS_NO_CREDIT` (402),
    `CAMPAIGNS_NO_CONSENT` / `CAMPAIGNS_SUPPRESSED` / `CAMPAIGNS_NO_PHONE` / `CAMPAIGNS_PAUSED` (409),
    `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` / `CAMPAIGNS_VENDOR_REFUSED` (422),
    `CAMPAIGNS_TOO_LONG` (400), `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), and `CAMPAIGNS_VENDOR_UNAVAILABLE` / `CAMPAIGNS_NOT_CONFIGURED`
    (503). One message per call; audited (`email_marketing.message.send`).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingMessage | Error]
    """

    kwargs = _get_kwargs(
        contact_id=contact_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingMessage | Error | None:
    """Send one SMS or WhatsApp message to one contact.

     Gated on `email_marketing.manage`. `channel: whatsapp` sends a Meta-approved `template` (with
    `template_language` and up to 20 `template_params`) from the organisation's OWN WhatsApp Business
    account; it costs 0 Zinn® credit (Meta bills that account) and still checks good standing, WhatsApp
    consent and the WhatsApp spike pause. A missing or malformed template is refused with
    `CAMPAIGNS_TEMPLATE_REQUIRED` (400) before anything else; no own account is
    `CAMPAIGNS_OWN_SENDER_REQUIRED` (409). An SMS is paid from the Zinn® credit balance. Every guard
    runs before the provider is called: the line and SMS switches, the account's good standing, the
    contact's SMS consent, this organisation's spike pause, an open country, and the credit — the price
    (parts x the country's price per part) is debited BEFORE sending and returned if the network refuses
    the message. Refusals carry a `refusal.campaigns.channel*` key: `CAMPAIGNS_NO_CREDIT` (402),
    `CAMPAIGNS_NO_CONSENT` / `CAMPAIGNS_SUPPRESSED` / `CAMPAIGNS_NO_PHONE` / `CAMPAIGNS_PAUSED` (409),
    `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` / `CAMPAIGNS_VENDOR_REFUSED` (422),
    `CAMPAIGNS_TOO_LONG` (400), `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), and `CAMPAIGNS_VENDOR_UNAVAILABLE` / `CAMPAIGNS_NOT_CONFIGURED`
    (503). One message per call; audited (`email_marketing.message.send`).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingMessage | Error
    """

    return sync_detailed(
        contact_id=contact_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingMessage | Error]:
    """Send one SMS or WhatsApp message to one contact.

     Gated on `email_marketing.manage`. `channel: whatsapp` sends a Meta-approved `template` (with
    `template_language` and up to 20 `template_params`) from the organisation's OWN WhatsApp Business
    account; it costs 0 Zinn® credit (Meta bills that account) and still checks good standing, WhatsApp
    consent and the WhatsApp spike pause. A missing or malformed template is refused with
    `CAMPAIGNS_TEMPLATE_REQUIRED` (400) before anything else; no own account is
    `CAMPAIGNS_OWN_SENDER_REQUIRED` (409). An SMS is paid from the Zinn® credit balance. Every guard
    runs before the provider is called: the line and SMS switches, the account's good standing, the
    contact's SMS consent, this organisation's spike pause, an open country, and the credit — the price
    (parts x the country's price per part) is debited BEFORE sending and returned if the network refuses
    the message. Refusals carry a `refusal.campaigns.channel*` key: `CAMPAIGNS_NO_CREDIT` (402),
    `CAMPAIGNS_NO_CONSENT` / `CAMPAIGNS_SUPPRESSED` / `CAMPAIGNS_NO_PHONE` / `CAMPAIGNS_PAUSED` (409),
    `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` / `CAMPAIGNS_VENDOR_REFUSED` (422),
    `CAMPAIGNS_TOO_LONG` (400), `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), and `CAMPAIGNS_VENDOR_UNAVAILABLE` / `CAMPAIGNS_NOT_CONFIGURED`
    (503). One message per call; audited (`email_marketing.message.send`).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingMessage | Error]
    """

    kwargs = _get_kwargs(
        contact_id=contact_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    contact_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingMessage | Error | None:
    """Send one SMS or WhatsApp message to one contact.

     Gated on `email_marketing.manage`. `channel: whatsapp` sends a Meta-approved `template` (with
    `template_language` and up to 20 `template_params`) from the organisation's OWN WhatsApp Business
    account; it costs 0 Zinn® credit (Meta bills that account) and still checks good standing, WhatsApp
    consent and the WhatsApp spike pause. A missing or malformed template is refused with
    `CAMPAIGNS_TEMPLATE_REQUIRED` (400) before anything else; no own account is
    `CAMPAIGNS_OWN_SENDER_REQUIRED` (409). An SMS is paid from the Zinn® credit balance. Every guard
    runs before the provider is called: the line and SMS switches, the account's good standing, the
    contact's SMS consent, this organisation's spike pause, an open country, and the credit — the price
    (parts x the country's price per part) is debited BEFORE sending and returned if the network refuses
    the message. Refusals carry a `refusal.campaigns.channel*` key: `CAMPAIGNS_NO_CREDIT` (402),
    `CAMPAIGNS_NO_CONSENT` / `CAMPAIGNS_SUPPRESSED` / `CAMPAIGNS_NO_PHONE` / `CAMPAIGNS_PAUSED` (409),
    `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` / `CAMPAIGNS_VENDOR_REFUSED` (422),
    `CAMPAIGNS_TOO_LONG` (400), `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` /
    `CAMPAIGNS_ACCOUNT_ON_HOLD` (403), and `CAMPAIGNS_VENDOR_UNAVAILABLE` / `CAMPAIGNS_NOT_CONFIGURED`
    (503). One message per call; audited (`email_marketing.message.send`).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingMessage | Error
    """

    return (
        await asyncio_detailed(
            contact_id=contact_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
