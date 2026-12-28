from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sms_marketing_campaign import SmsMarketingCampaign
from ...models.sms_marketing_campaign_write import SmsMarketingCampaignWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    campaign_id: UUID,
    *,
    body: SmsMarketingCampaignWrite,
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
        "method": "patch",
        "url": "/v1/email-marketing/sms/campaigns/{campaign_id}".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SmsMarketingCampaign | None:
    if response.status_code == 200:
        response_200 = SmsMarketingCampaign.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    body: SmsMarketingCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SmsMarketingCampaign]:
    """Edit a draft (or a refused campaign, which returns to draft).

     Gated on `email_marketing.manage`. A campaign that is sending, paused or sent cannot be edited
    (`409`). A `segment_id` is a 422: segments narrow e-mail campaigns only.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SmsMarketingCampaignWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SmsMarketingCampaign]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        body=body,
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
    body: SmsMarketingCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | SmsMarketingCampaign | None:
    """Edit a draft (or a refused campaign, which returns to draft).

     Gated on `email_marketing.manage`. A campaign that is sending, paused or sent cannot be edited
    (`409`). A `segment_id` is a 422: segments narrow e-mail campaigns only.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SmsMarketingCampaignWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SmsMarketingCampaign
    """

    return sync_detailed(
        campaign_id=campaign_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SmsMarketingCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SmsMarketingCampaign]:
    """Edit a draft (or a refused campaign, which returns to draft).

     Gated on `email_marketing.manage`. A campaign that is sending, paused or sent cannot be edited
    (`409`). A `segment_id` is a 422: segments narrow e-mail campaigns only.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SmsMarketingCampaignWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SmsMarketingCampaign]
    """

    kwargs = _get_kwargs(
        campaign_id=campaign_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    campaign_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SmsMarketingCampaignWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | SmsMarketingCampaign | None:
    """Edit a draft (or a refused campaign, which returns to draft).

     Gated on `email_marketing.manage`. A campaign that is sending, paused or sent cannot be edited
    (`409`). A `segment_id` is a 422: segments narrow e-mail campaigns only.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SmsMarketingCampaignWrite):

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
            body=body,
            org_id=org_id,
        )
    ).parsed
