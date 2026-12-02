from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_campaign import EmailMarketingCampaign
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
        "url": "/v1/email-marketing/campaigns/{campaign_id}/send".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingCampaign | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingCampaign.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = EmailMarketingCampaign.from_dict(response.json())

        return response_202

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingCampaign | Error]:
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
) -> Response[EmailMarketingCampaign | Error]:
    """Start sending a campaign to its list.

     Gated on `email_marketing.manage`. The abuse gate runs first, in order: the line is open, the
    account is in good standing, the plan includes e-mail, the campaign is complete, the sending
    connection is verified (Zinn® sending is refused while it warms up), the From domain publishes SPF
    and DMARC, sending is not paused, someone on the list may be mailed, the plan's monthly e-mails
    cover the list, and staff have reviewed an account above the monthly review line. Each refusal is
    its own `409` code. On `202` a durable workflow sends in batches; a new sender's daily volume ramps
    up with clean sending days, and a bounce or complaint rate over the line pauses the account's
    sending.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaign | Error]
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
) -> EmailMarketingCampaign | Error | None:
    """Start sending a campaign to its list.

     Gated on `email_marketing.manage`. The abuse gate runs first, in order: the line is open, the
    account is in good standing, the plan includes e-mail, the campaign is complete, the sending
    connection is verified (Zinn® sending is refused while it warms up), the From domain publishes SPF
    and DMARC, sending is not paused, someone on the list may be mailed, the plan's monthly e-mails
    cover the list, and staff have reviewed an account above the monthly review line. Each refusal is
    its own `409` code. On `202` a durable workflow sends in batches; a new sender's daily volume ramps
    up with clean sending days, and a bounce or complaint rate over the line pauses the account's
    sending.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaign | Error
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
) -> Response[EmailMarketingCampaign | Error]:
    """Start sending a campaign to its list.

     Gated on `email_marketing.manage`. The abuse gate runs first, in order: the line is open, the
    account is in good standing, the plan includes e-mail, the campaign is complete, the sending
    connection is verified (Zinn® sending is refused while it warms up), the From domain publishes SPF
    and DMARC, sending is not paused, someone on the list may be mailed, the plan's monthly e-mails
    cover the list, and staff have reviewed an account above the monthly review line. Each refusal is
    its own `409` code. On `202` a durable workflow sends in batches; a new sender's daily volume ramps
    up with clean sending days, and a bounce or complaint rate over the line pauses the account's
    sending.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingCampaign | Error]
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
) -> EmailMarketingCampaign | Error | None:
    """Start sending a campaign to its list.

     Gated on `email_marketing.manage`. The abuse gate runs first, in order: the line is open, the
    account is in good standing, the plan includes e-mail, the campaign is complete, the sending
    connection is verified (Zinn® sending is refused while it warms up), the From domain publishes SPF
    and DMARC, sending is not paused, someone on the list may be mailed, the plan's monthly e-mails
    cover the list, and staff have reviewed an account above the monthly review line. Each refusal is
    its own `409` code. On `202` a durable workflow sends in batches; a new sender's daily volume ramps
    up with clean sending days, and a bounce or complaint rate over the line pauses the account's
    sending.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingCampaign | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
