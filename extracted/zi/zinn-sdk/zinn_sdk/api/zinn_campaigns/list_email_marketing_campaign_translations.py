from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_campaign_translations import EmailMarketingCampaignTranslations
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
        "method": "get",
        "url": "/v1/email-marketing/campaigns/{campaign_id}/translations".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingCampaignTranslations | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingCampaignTranslations.from_dict(response.json())

        return response_200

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
) -> Response[EmailMarketingCampaignTranslations | Error]:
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
) -> Response[EmailMarketingCampaignTranslations | Error]:
    """Each contact language of a campaign's list and whether its translation is current.

     Gated on `email_marketing.view`. The languages are the distinct languages of the list's subscribed
    contacts, mapped onto the 58 platform languages, minus the campaign's `source_locale`. `state` is
    `current` (made from the copy as it is now), `stale` (the copy changed since; the contact gets the
    source copy until it is translated again) or `missing`. A row with `wanted: false` is a translation
    kept for a language no contact uses any more.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTranslations | Error]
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
) -> EmailMarketingCampaignTranslations | Error | None:
    """Each contact language of a campaign's list and whether its translation is current.

     Gated on `email_marketing.view`. The languages are the distinct languages of the list's subscribed
    contacts, mapped onto the 58 platform languages, minus the campaign's `source_locale`. `state` is
    `current` (made from the copy as it is now), `stale` (the copy changed since; the contact gets the
    source copy until it is translated again) or `missing`. A row with `wanted: false` is a translation
    kept for a language no contact uses any more.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTranslations | Error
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
) -> Response[EmailMarketingCampaignTranslations | Error]:
    """Each contact language of a campaign's list and whether its translation is current.

     Gated on `email_marketing.view`. The languages are the distinct languages of the list's subscribed
    contacts, mapped onto the 58 platform languages, minus the campaign's `source_locale`. `state` is
    `current` (made from the copy as it is now), `stale` (the copy changed since; the contact gets the
    source copy until it is translated again) or `missing`. A row with `wanted: false` is a translation
    kept for a language no contact uses any more.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTranslations | Error]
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
) -> EmailMarketingCampaignTranslations | Error | None:
    """Each contact language of a campaign's list and whether its translation is current.

     Gated on `email_marketing.view`. The languages are the distinct languages of the list's subscribed
    contacts, mapped onto the 58 platform languages, minus the campaign's `source_locale`. `state` is
    `current` (made from the copy as it is now), `stale` (the copy changed since; the contact gets the
    source copy until it is translated again) or `missing`. A row with `wanted: false` is a translation
    kept for a language no contact uses any more.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTranslations | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
