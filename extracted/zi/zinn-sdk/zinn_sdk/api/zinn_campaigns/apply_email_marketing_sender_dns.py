from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.apply_email_marketing_sender_dns_body import ApplyEmailMarketingSenderDnsBody
from ...models.apply_email_marketing_sender_dns_response_200 import ApplyEmailMarketingSenderDnsResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sender_id: UUID,
    *,
    body: ApplyEmailMarketingSenderDnsBody,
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
        "url": "/v1/email-marketing/senders/{sender_id}/dns".format(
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
) -> ApplyEmailMarketingSenderDnsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = ApplyEmailMarketingSenderDnsResponse200.from_dict(response.json())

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
) -> Response[ApplyEmailMarketingSenderDnsResponse200 | Error]:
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
    body: ApplyEmailMarketingSenderDnsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[ApplyEmailMarketingSenderDnsResponse200 | Error]:
    """Add the previewed sending records to your DNS, with your consent.

     Gated on `email_marketing.manage`. `consent` must be `true` (`refusal.campaigns.dnsConsent`
    otherwise). The plan is computed again at this moment, never taken from an earlier preview, then
    written, audit-logged (`email_marketing.sender.dns_write`) and the domain checked again, so `health`
    is the reading the internet gives now. A zone we do not serve is refused
    (`refusal.campaigns.dnsNotOurs`) and nothing is written.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ApplyEmailMarketingSenderDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplyEmailMarketingSenderDnsResponse200 | Error]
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
    body: ApplyEmailMarketingSenderDnsBody,
    org_id: UUID | Unset = UNSET,
) -> ApplyEmailMarketingSenderDnsResponse200 | Error | None:
    """Add the previewed sending records to your DNS, with your consent.

     Gated on `email_marketing.manage`. `consent` must be `true` (`refusal.campaigns.dnsConsent`
    otherwise). The plan is computed again at this moment, never taken from an earlier preview, then
    written, audit-logged (`email_marketing.sender.dns_write`) and the domain checked again, so `health`
    is the reading the internet gives now. A zone we do not serve is refused
    (`refusal.campaigns.dnsNotOurs`) and nothing is written.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ApplyEmailMarketingSenderDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplyEmailMarketingSenderDnsResponse200 | Error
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
    body: ApplyEmailMarketingSenderDnsBody,
    org_id: UUID | Unset = UNSET,
) -> Response[ApplyEmailMarketingSenderDnsResponse200 | Error]:
    """Add the previewed sending records to your DNS, with your consent.

     Gated on `email_marketing.manage`. `consent` must be `true` (`refusal.campaigns.dnsConsent`
    otherwise). The plan is computed again at this moment, never taken from an earlier preview, then
    written, audit-logged (`email_marketing.sender.dns_write`) and the domain checked again, so `health`
    is the reading the internet gives now. A zone we do not serve is refused
    (`refusal.campaigns.dnsNotOurs`) and nothing is written.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ApplyEmailMarketingSenderDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplyEmailMarketingSenderDnsResponse200 | Error]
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
    body: ApplyEmailMarketingSenderDnsBody,
    org_id: UUID | Unset = UNSET,
) -> ApplyEmailMarketingSenderDnsResponse200 | Error | None:
    """Add the previewed sending records to your DNS, with your consent.

     Gated on `email_marketing.manage`. `consent` must be `true` (`refusal.campaigns.dnsConsent`
    otherwise). The plan is computed again at this moment, never taken from an earlier preview, then
    written, audit-logged (`email_marketing.sender.dns_write`) and the domain checked again, so `health`
    is the reading the internet gives now. A zone we do not serve is refused
    (`refusal.campaigns.dnsNotOurs`) and nothing is written.

    Args:
        sender_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ApplyEmailMarketingSenderDnsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplyEmailMarketingSenderDnsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            sender_id=sender_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
