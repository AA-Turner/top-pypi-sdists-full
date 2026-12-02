from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sms_marketing_campaign import SmsMarketingCampaign
from ...types import UNSET, Response, Unset


def _get_kwargs(
    campaign_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/sms/campaigns/{campaign_id}/send".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SmsMarketingCampaign | None:
    if response.status_code == 200:
        response_200 = SmsMarketingCampaign.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = SmsMarketingCampaign.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SmsMarketingCampaign]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SmsMarketingCampaign]:
    """Start sending an SMS to everyone on its list who agreed to SMS — or resume one paused for credit.

     Gated on `email_marketing.manage`. The gate runs first, in order: the line is open, SMS is open to
    the account, the account is in good standing, the campaign is complete and within the length limit,
    SMS is not paused, someone on the list may be texted (a member, subscribed, with a number, an SMS
    consent and no STOP), and staff have reviewed a send above the review size. Each refusal is its own
    `409` code (`CAMPAIGNS_SMS_<CODE>`). On `202` a durable workflow sends in batches; each message is
    priced and paid from the account's credit before it leaves. When the credit runs out the campaign
    pauses (`no_credit`) and this call resumes it after a top-up. STOP replies or carrier rejections
    over the line pause the account's SMS; staff resume it. A `whatsapp` campaign runs the same gate on
    WhatsApp's own switch, consent and pause, needs a complete template and the organisation's own
    connected WhatsApp Business account (`own_sender_required`), and costs 0 Zinn® credit (Meta bills
    that account). If Meta stops accepting that account's messages the campaign pauses as
    `whatsapp_not_ready`; the customer fixes the account and this call resumes it. A WhatsApp pause
    never pauses SMS campaigns, and the reverse.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SmsMarketingCampaign]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SmsMarketingCampaign | None:
    """Start sending an SMS to everyone on its list who agreed to SMS — or resume one paused for credit.

     Gated on `email_marketing.manage`. The gate runs first, in order: the line is open, SMS is open to
    the account, the account is in good standing, the campaign is complete and within the length limit,
    SMS is not paused, someone on the list may be texted (a member, subscribed, with a number, an SMS
    consent and no STOP), and staff have reviewed a send above the review size. Each refusal is its own
    `409` code (`CAMPAIGNS_SMS_<CODE>`). On `202` a durable workflow sends in batches; each message is
    priced and paid from the account's credit before it leaves. When the credit runs out the campaign
    pauses (`no_credit`) and this call resumes it after a top-up. STOP replies or carrier rejections
    over the line pause the account's SMS; staff resume it. A `whatsapp` campaign runs the same gate on
    WhatsApp's own switch, consent and pause, needs a complete template and the organisation's own
    connected WhatsApp Business account (`own_sender_required`), and costs 0 Zinn® credit (Meta bills
    that account). If Meta stops accepting that account's messages the campaign pauses as
    `whatsapp_not_ready`; the customer fixes the account and this call resumes it. A WhatsApp pause
    never pauses SMS campaigns, and the reverse.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SmsMarketingCampaign
    """

    return sync_detailed(
        campaign_id=campaign_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SmsMarketingCampaign]:
    """Start sending an SMS to everyone on its list who agreed to SMS — or resume one paused for credit.

     Gated on `email_marketing.manage`. The gate runs first, in order: the line is open, SMS is open to
    the account, the account is in good standing, the campaign is complete and within the length limit,
    SMS is not paused, someone on the list may be texted (a member, subscribed, with a number, an SMS
    consent and no STOP), and staff have reviewed a send above the review size. Each refusal is its own
    `409` code (`CAMPAIGNS_SMS_<CODE>`). On `202` a durable workflow sends in batches; each message is
    priced and paid from the account's credit before it leaves. When the credit runs out the campaign
    pauses (`no_credit`) and this call resumes it after a top-up. STOP replies or carrier rejections
    over the line pause the account's SMS; staff resume it. A `whatsapp` campaign runs the same gate on
    WhatsApp's own switch, consent and pause, needs a complete template and the organisation's own
    connected WhatsApp Business account (`own_sender_required`), and costs 0 Zinn® credit (Meta bills
    that account). If Meta stops accepting that account's messages the campaign pauses as
    `whatsapp_not_ready`; the customer fixes the account and this call resumes it. A WhatsApp pause
    never pauses SMS campaigns, and the reverse.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SmsMarketingCampaign]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SmsMarketingCampaign | None:
    """Start sending an SMS to everyone on its list who agreed to SMS — or resume one paused for credit.

     Gated on `email_marketing.manage`. The gate runs first, in order: the line is open, SMS is open to
    the account, the account is in good standing, the campaign is complete and within the length limit,
    SMS is not paused, someone on the list may be texted (a member, subscribed, with a number, an SMS
    consent and no STOP), and staff have reviewed a send above the review size. Each refusal is its own
    `409` code (`CAMPAIGNS_SMS_<CODE>`). On `202` a durable workflow sends in batches; each message is
    priced and paid from the account's credit before it leaves. When the credit runs out the campaign
    pauses (`no_credit`) and this call resumes it after a top-up. STOP replies or carrier rejections
    over the line pause the account's SMS; staff resume it. A `whatsapp` campaign runs the same gate on
    WhatsApp's own switch, consent and pause, needs a complete template and the organisation's own
    connected WhatsApp Business account (`own_sender_required`), and costs 0 Zinn® credit (Meta bills
    that account). If Meta stops accepting that account's messages the campaign pauses as
    `whatsapp_not_ready`; the customer fixes the account and this call resumes it. A WhatsApp pause
    never pauses SMS campaigns, and the reverse.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SmsMarketingCampaign
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
