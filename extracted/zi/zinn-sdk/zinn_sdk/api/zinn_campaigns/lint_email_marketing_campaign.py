from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_lint import EmailMarketingLint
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
        "url": "/v1/email-marketing/campaigns/{campaign_id}/lint".format(
            campaign_id=quote(str(campaign_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingLint | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingLint.from_dict(response.json())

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
) -> Response[EmailMarketingLint | Error]:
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
) -> Response[EmailMarketingLint | Error]:
    """Check a campaign's copy for deliverability problems before it is sent.

     Gated on `email_marketing.view`. Rules only, run during the request, nothing billed: the subject
    (missing, too long, shouting, repeated punctuation, a fake `Re:`), the body (missing, tags mail
    clients strip, size over Gmail's clipping line, the image-to-text ratio, images without `alt`),
    every link (not http(s), an IP address, a public URL shortener, plain http, visible text naming a
    different domain than the link), the postal address the footer needs, and phrases spam filters
    score. Each finding is a stable `code` with a `severity` and `params`; the dashboard words it in the
    reader's language. The unsubscribe link and postal address are added to every message, so a body
    without them is not a finding.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingLint | Error]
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
) -> EmailMarketingLint | Error | None:
    """Check a campaign's copy for deliverability problems before it is sent.

     Gated on `email_marketing.view`. Rules only, run during the request, nothing billed: the subject
    (missing, too long, shouting, repeated punctuation, a fake `Re:`), the body (missing, tags mail
    clients strip, size over Gmail's clipping line, the image-to-text ratio, images without `alt`),
    every link (not http(s), an IP address, a public URL shortener, plain http, visible text naming a
    different domain than the link), the postal address the footer needs, and phrases spam filters
    score. Each finding is a stable `code` with a `severity` and `params`; the dashboard words it in the
    reader's language. The unsubscribe link and postal address are added to every message, so a body
    without them is not a finding.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingLint | Error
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
) -> Response[EmailMarketingLint | Error]:
    """Check a campaign's copy for deliverability problems before it is sent.

     Gated on `email_marketing.view`. Rules only, run during the request, nothing billed: the subject
    (missing, too long, shouting, repeated punctuation, a fake `Re:`), the body (missing, tags mail
    clients strip, size over Gmail's clipping line, the image-to-text ratio, images without `alt`),
    every link (not http(s), an IP address, a public URL shortener, plain http, visible text naming a
    different domain than the link), the postal address the footer needs, and phrases spam filters
    score. Each finding is a stable `code` with a `severity` and `params`; the dashboard words it in the
    reader's language. The unsubscribe link and postal address are added to every message, so a body
    without them is not a finding.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingLint | Error]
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
) -> EmailMarketingLint | Error | None:
    """Check a campaign's copy for deliverability problems before it is sent.

     Gated on `email_marketing.view`. Rules only, run during the request, nothing billed: the subject
    (missing, too long, shouting, repeated punctuation, a fake `Re:`), the body (missing, tags mail
    clients strip, size over Gmail's clipping line, the image-to-text ratio, images without `alt`),
    every link (not http(s), an IP address, a public URL shortener, plain http, visible text naming a
    different domain than the link), the postal address the footer needs, and phrases spam filters
    score. Each finding is a stable `code` with a `severity` and `params`; the dashboard words it in the
    reader's language. The unsubscribe link and postal address are added to every message, so a body
    without them is not a finding.

    Args:
        campaign_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingLint | Error
    """

    return (
        await asyncio_detailed(
            campaign_id=campaign_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
