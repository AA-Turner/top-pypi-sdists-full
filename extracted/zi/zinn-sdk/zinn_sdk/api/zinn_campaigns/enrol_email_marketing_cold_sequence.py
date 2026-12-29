from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_enrol_request import EmailMarketingColdEnrolRequest
from ...models.email_marketing_cold_enrol_result import EmailMarketingColdEnrolResult
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sequence_id: UUID,
    *,
    body: EmailMarketingColdEnrolRequest,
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
        "url": "/v1/email-marketing/cold/sequences/{sequence_id}/enrol".format(
            sequence_id=quote(str(sequence_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdEnrolResult | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdEnrolResult.from_dict(response.json())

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

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdEnrolResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdEnrolRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdEnrolResult | Error]:
    """Enrol leads by id or by import (at most 10,000 per request).

     Gated on `email_marketing.manage`. Suppressed leads and leads already in the sequence are skipped
    and counted. Each new lead is given the sequence mailbox with the most room and keeps it for every
    step. An AI assistant cannot add leads to a running sequence that contains text messages (`403`,
    `coldTextNeedsPerson`), nor switch on its lead autopilot; a person does that in the dashboard.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdEnrolRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdEnrolResult | Error]
    """

    kwargs = _get_kwargs(
        sequence_id=sequence_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdEnrolRequest,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdEnrolResult | Error | None:
    """Enrol leads by id or by import (at most 10,000 per request).

     Gated on `email_marketing.manage`. Suppressed leads and leads already in the sequence are skipped
    and counted. Each new lead is given the sequence mailbox with the most room and keeps it for every
    step. An AI assistant cannot add leads to a running sequence that contains text messages (`403`,
    `coldTextNeedsPerson`), nor switch on its lead autopilot; a person does that in the dashboard.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdEnrolRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdEnrolResult | Error
    """

    return sync_detailed(
        sequence_id=sequence_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdEnrolRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdEnrolResult | Error]:
    """Enrol leads by id or by import (at most 10,000 per request).

     Gated on `email_marketing.manage`. Suppressed leads and leads already in the sequence are skipped
    and counted. Each new lead is given the sequence mailbox with the most room and keeps it for every
    step. An AI assistant cannot add leads to a running sequence that contains text messages (`403`,
    `coldTextNeedsPerson`), nor switch on its lead autopilot; a person does that in the dashboard.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdEnrolRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdEnrolResult | Error]
    """

    kwargs = _get_kwargs(
        sequence_id=sequence_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    sequence_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdEnrolRequest,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdEnrolResult | Error | None:
    """Enrol leads by id or by import (at most 10,000 per request).

     Gated on `email_marketing.manage`. Suppressed leads and leads already in the sequence are skipped
    and counted. Each new lead is given the sequence mailbox with the most room and keeps it for every
    step. An AI assistant cannot add leads to a running sequence that contains text messages (`403`,
    `coldTextNeedsPerson`), nor switch on its lead autopilot; a person does that in the dashboard.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdEnrolRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdEnrolResult | Error
    """

    return (
        await asyncio_detailed(
            sequence_id=sequence_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
