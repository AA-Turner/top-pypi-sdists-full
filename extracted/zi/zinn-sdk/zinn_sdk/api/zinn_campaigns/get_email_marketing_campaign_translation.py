from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_campaign_translation import EmailMarketingCampaignTranslation
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    campaign_id: UUID,
    locale: str,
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
        "url": "/v1/email-marketing/campaigns/{campaign_id}/translations/{locale}".format(
            campaign_id=quote(str(campaign_id), safe=""),
            locale=quote(str(locale), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingCampaignTranslation | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingCampaignTranslation.from_dict(response.json())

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
) -> Response[EmailMarketingCampaignTranslation | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    campaign_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingCampaignTranslation | Error]:
    """One language's copy of a campaign, for the editor's language preview.

     Gated on `email_marketing.view`. Returns the translated subject, preheader, HTML and plain text for
    one language. `state` is `current` (made from the copy as it is now) or `stale` (the copy changed
    since; sends use the source copy until it is translated again). A language with no translation
    answers `404`.

    Args:
        campaign_id (UUID):
        locale (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTranslation | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        locale=locale,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    campaign_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingCampaignTranslation | Error | None:
    """One language's copy of a campaign, for the editor's language preview.

     Gated on `email_marketing.view`. Returns the translated subject, preheader, HTML and plain text for
    one language. `state` is `current` (made from the copy as it is now) or `stale` (the copy changed
    since; sends use the source copy until it is translated again). A language with no translation
    answers `404`.

    Args:
        campaign_id (UUID):
        locale (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTranslation | Error
    """

    return sync_detailed(
        campaign_id=campaign_id,
        locale=locale,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    campaign_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingCampaignTranslation | Error]:
    """One language's copy of a campaign, for the editor's language preview.

     Gated on `email_marketing.view`. Returns the translated subject, preheader, HTML and plain text for
    one language. `state` is `current` (made from the copy as it is now) or `stale` (the copy changed
    since; sends use the source copy until it is translated again). A language with no translation
    answers `404`.

    Args:
        campaign_id (UUID):
        locale (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaignTranslation | Error]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        locale=locale,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    campaign_id: UUID,
    locale: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingCampaignTranslation | Error | None:
    """One language's copy of a campaign, for the editor's language preview.

     Gated on `email_marketing.view`. Returns the translated subject, preheader, HTML and plain text for
    one language. `state` is `current` (made from the copy as it is now) or `stale` (the copy changed
    since; sends use the source copy until it is translated again). A language with no translation
    answers `404`.

    Args:
        campaign_id (UUID):
        locale (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaignTranslation | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            locale=locale,
            client=client,
            org_id=org_id,
        )
    ).parsed
