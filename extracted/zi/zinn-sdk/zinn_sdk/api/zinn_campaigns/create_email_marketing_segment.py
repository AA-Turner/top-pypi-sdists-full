from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_segment import EmailMarketingSegment
from ...models.email_marketing_segment_write import EmailMarketingSegmentWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingSegmentWrite,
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
        "url": "/v1/email-marketing/segments",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingSegment | Error | None:
    if response.status_code == 201:
        response_201 = EmailMarketingSegment.from_dict(response.json())

        return response_201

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
) -> Response[EmailMarketingSegment | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSegment | Error]:
    """Save a segment (a named rule set over the organisation's contacts).

     Gated on `email_marketing.manage`. Audit action `email_marketing.segment.create`. A name already
    used (case-blind) is a 409 `refusal.campaigns.segmentNameTaken`; rules that cannot be used, or no
    rules at all, are a 422 `refusal.campaigns.segmentInvalid`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSegmentWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSegment | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSegment | Error | None:
    """Save a segment (a named rule set over the organisation's contacts).

     Gated on `email_marketing.manage`. Audit action `email_marketing.segment.create`. A name already
    used (case-blind) is a 409 `refusal.campaigns.segmentNameTaken`; rules that cannot be used, or no
    rules at all, are a 422 `refusal.campaigns.segmentInvalid`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSegmentWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSegment | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingSegment | Error]:
    """Save a segment (a named rule set over the organisation's contacts).

     Gated on `email_marketing.manage`. Audit action `email_marketing.segment.create`. A name already
    used (case-blind) is a 409 `refusal.campaigns.segmentNameTaken`; rules that cannot be used, or no
    rules at all, are a 422 `refusal.campaigns.segmentInvalid`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSegmentWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingSegment | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingSegmentWrite,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingSegment | Error | None:
    """Save a segment (a named rule set over the organisation's contacts).

     Gated on `email_marketing.manage`. Audit action `email_marketing.segment.create`. A name already
    used (case-blind) is a 409 `refusal.campaigns.segmentNameTaken`; rules that cannot be used, or no
    rules at all, are a 422 `refusal.campaigns.segmentInvalid`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingSegmentWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingSegment | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
