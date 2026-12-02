from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_campaign_translate_result import EmailMarketingCampaignTranslateResult
from ...models.error import Error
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
        "url": "/v1/email-marketing/campaigns/{campaign_id}/translate".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingCampaignTranslateResult | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingCampaignTranslateResult.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = EmailMarketingCampaignTranslateResult.from_dict(response.json())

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
) -> Response[EmailMarketingCampaignTranslateResult | Error]:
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
) -> Response[EmailMarketingCampaignTranslateResult | Error]:
    """Translate a campaign into every contact language that is missing or stale.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that makes TWO batched calls on
    the house translation model for every missing or stale language at once: the short fields (subject,
    subject B, preheader, plain text) and the HTML body. Merge tags such as `{{first_name}}` are kept.
    It is the customer's AI use, metered on the organisation's AI meter (credits, then the included
    allowance; listed on the AI spend page as "Translating campaign emails"). Nothing to translate
    answers `200` with `started: false` and spends nothing. Refused with `402` before anything starts
    while the account is on hold (`refusal.campaigns.translateOnHold`) or when no credits or allowance
    are left (`refusal.campaigns.translateNoAllowance`). Each contact is sent the current translation
    for their language, else the source copy. Audited as `email_marketing.campaign.translate`.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTranslateResult | Error]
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
) -> EmailMarketingCampaignTranslateResult | Error | None:
    """Translate a campaign into every contact language that is missing or stale.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that makes TWO batched calls on
    the house translation model for every missing or stale language at once: the short fields (subject,
    subject B, preheader, plain text) and the HTML body. Merge tags such as `{{first_name}}` are kept.
    It is the customer's AI use, metered on the organisation's AI meter (credits, then the included
    allowance; listed on the AI spend page as "Translating campaign emails"). Nothing to translate
    answers `200` with `started: false` and spends nothing. Refused with `402` before anything starts
    while the account is on hold (`refusal.campaigns.translateOnHold`) or when no credits or allowance
    are left (`refusal.campaigns.translateNoAllowance`). Each contact is sent the current translation
    for their language, else the source copy. Audited as `email_marketing.campaign.translate`.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTranslateResult | Error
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
) -> Response[EmailMarketingCampaignTranslateResult | Error]:
    """Translate a campaign into every contact language that is missing or stale.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that makes TWO batched calls on
    the house translation model for every missing or stale language at once: the short fields (subject,
    subject B, preheader, plain text) and the HTML body. Merge tags such as `{{first_name}}` are kept.
    It is the customer's AI use, metered on the organisation's AI meter (credits, then the included
    allowance; listed on the AI spend page as "Translating campaign emails"). Nothing to translate
    answers `200` with `started: false` and spends nothing. Refused with `402` before anything starts
    while the account is on hold (`refusal.campaigns.translateOnHold`) or when no credits or allowance
    are left (`refusal.campaigns.translateNoAllowance`). Each contact is sent the current translation
    for their language, else the source copy. Audited as `email_marketing.campaign.translate`.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTranslateResult | Error]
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
) -> EmailMarketingCampaignTranslateResult | Error | None:
    """Translate a campaign into every contact language that is missing or stale.

     Gated on `email_marketing.manage`. Starts a durable workflow (`202`) that makes TWO batched calls on
    the house translation model for every missing or stale language at once: the short fields (subject,
    subject B, preheader, plain text) and the HTML body. Merge tags such as `{{first_name}}` are kept.
    It is the customer's AI use, metered on the organisation's AI meter (credits, then the included
    allowance; listed on the AI spend page as "Translating campaign emails"). Nothing to translate
    answers `200` with `started: false` and spends nothing. Refused with `402` before anything starts
    while the account is on hold (`refusal.campaigns.translateOnHold`) or when no credits or allowance
    are left (`refusal.campaigns.translateNoAllowance`). Each contact is sent the current translation
    for their language, else the source copy. Audited as `email_marketing.campaign.translate`.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTranslateResult | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
