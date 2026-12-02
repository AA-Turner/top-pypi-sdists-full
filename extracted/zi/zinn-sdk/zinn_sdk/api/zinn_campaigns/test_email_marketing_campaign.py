from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_test_result import EmailMarketingTestResult
from ...models.error import Error
from ...models.test_email_marketing_campaign_body import TestEmailMarketingCampaignBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    campaign_id: UUID,
    *,
    body: TestEmailMarketingCampaignBody,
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
        "url": "/v1/email-marketing/campaigns/{campaign_id}/test".format(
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
) -> EmailMarketingTestResult | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingTestResult.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 502:
        response_502 = EmailMarketingTestResult.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingTestResult | Error]:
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
    body: TestEmailMarketingCampaignBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingTestResult | Error]:
    """Send one test copy now to a member of the organisation.

     Gated on `email_marketing.manage`. Interactive: sent during the request through the campaign's own
    connection, subject prefixed `[TEST]`, links not tracked. Only an address that belongs to a member
    of the organisation is accepted.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TestEmailMarketingCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingTestResult | Error]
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
    body: TestEmailMarketingCampaignBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingTestResult | Error | None:
    """Send one test copy now to a member of the organisation.

     Gated on `email_marketing.manage`. Interactive: sent during the request through the campaign's own
    connection, subject prefixed `[TEST]`, links not tracked. Only an address that belongs to a member
    of the organisation is accepted.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TestEmailMarketingCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingTestResult | Error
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
    body: TestEmailMarketingCampaignBody,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingTestResult | Error]:
    """Send one test copy now to a member of the organisation.

     Gated on `email_marketing.manage`. Interactive: sent during the request through the campaign's own
    connection, subject prefixed `[TEST]`, links not tracked. Only an address that belongs to a member
    of the organisation is accepted.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TestEmailMarketingCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingTestResult | Error]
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
    body: TestEmailMarketingCampaignBody,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingTestResult | Error | None:
    """Send one test copy now to a member of the organisation.

     Gated on `email_marketing.manage`. Interactive: sent during the request through the campaign's own
    connection, subject prefixed `[TEST]`, links not tracked. Only an address that belongs to a member
    of the organisation is accepted.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (TestEmailMarketingCampaignBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingTestResult | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
