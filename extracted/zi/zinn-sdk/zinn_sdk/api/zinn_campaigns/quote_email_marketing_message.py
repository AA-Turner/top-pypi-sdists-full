from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.quote_email_marketing_message_body import QuoteEmailMarketingMessageBody
from ...models.quote_email_marketing_message_response_200 import QuoteEmailMarketingMessageResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    contact_id: UUID,
    *,
    body: QuoteEmailMarketingMessageBody,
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
        "url": "/v1/email-marketing/contacts/{contact_id}/messages/quote".format(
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
) -> Error | QuoteEmailMarketingMessageResponse200 | None:
    if response.status_code == 200:
        response_200 = QuoteEmailMarketingMessageResponse200.from_dict(response.json())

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
) -> Response[Error | QuoteEmailMarketingMessageResponse200]:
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
    body: QuoteEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | QuoteEmailMarketingMessageResponse200]:
    """Price one SMS to one contact before it is sent.

     Gated on `email_marketing.manage`. Prices the text exactly as `sendEmailMarketingMessage` would (the
    contact's country, the parts the text needs and the price per part, margin included) so the screen
    can show the cost beside Send. Read-only: nothing is sent, debited or reserved, and nothing is
    audited. Refusals carry the same `refusal.campaigns.channel*` keys as a send: `CAMPAIGNS_NO_PHONE` /
    `CAMPAIGNS_SUPPRESSED` (409), `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` (422),
    `CAMPAIGNS_TOO_LONG` (400) and `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` (403).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteEmailMarketingMessageResponse200]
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
    body: QuoteEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> Error | QuoteEmailMarketingMessageResponse200 | None:
    """Price one SMS to one contact before it is sent.

     Gated on `email_marketing.manage`. Prices the text exactly as `sendEmailMarketingMessage` would (the
    contact's country, the parts the text needs and the price per part, margin included) so the screen
    can show the cost beside Send. Read-only: nothing is sent, debited or reserved, and nothing is
    audited. Refusals carry the same `refusal.campaigns.channel*` keys as a send: `CAMPAIGNS_NO_PHONE` /
    `CAMPAIGNS_SUPPRESSED` (409), `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` (422),
    `CAMPAIGNS_TOO_LONG` (400) and `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` (403).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteEmailMarketingMessageResponse200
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
    body: QuoteEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | QuoteEmailMarketingMessageResponse200]:
    """Price one SMS to one contact before it is sent.

     Gated on `email_marketing.manage`. Prices the text exactly as `sendEmailMarketingMessage` would (the
    contact's country, the parts the text needs and the price per part, margin included) so the screen
    can show the cost beside Send. Read-only: nothing is sent, debited or reserved, and nothing is
    audited. Refusals carry the same `refusal.campaigns.channel*` keys as a send: `CAMPAIGNS_NO_PHONE` /
    `CAMPAIGNS_SUPPRESSED` (409), `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` (422),
    `CAMPAIGNS_TOO_LONG` (400) and `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` (403).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | QuoteEmailMarketingMessageResponse200]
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
    body: QuoteEmailMarketingMessageBody,
    org_id: UUID | Unset = UNSET,
) -> Error | QuoteEmailMarketingMessageResponse200 | None:
    """Price one SMS to one contact before it is sent.

     Gated on `email_marketing.manage`. Prices the text exactly as `sendEmailMarketingMessage` would (the
    contact's country, the parts the text needs and the price per part, margin included) so the screen
    can show the cost beside Send. Read-only: nothing is sent, debited or reserved, and nothing is
    audited. Refusals carry the same `refusal.campaigns.channel*` keys as a send: `CAMPAIGNS_NO_PHONE` /
    `CAMPAIGNS_SUPPRESSED` (409), `CAMPAIGNS_UNPRICED` / `CAMPAIGNS_COUNTRY_NOT_OPEN` (422),
    `CAMPAIGNS_TOO_LONG` (400) and `CAMPAIGNS_NOT_OPEN` / `CAMPAIGNS_CHANNEL_OFF` (403).

    Args:
        contact_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (QuoteEmailMarketingMessageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | QuoteEmailMarketingMessageResponse200
    """

    return (
        await asyncio_detailed(
            contact_id=contact_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
