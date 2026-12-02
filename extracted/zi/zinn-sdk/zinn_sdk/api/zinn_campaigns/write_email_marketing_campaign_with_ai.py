from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_ai_draft import EmailMarketingAiDraft
from ...models.email_marketing_ai_write_request import EmailMarketingAiWriteRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: EmailMarketingAiWriteRequest,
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
        "url": "/v1/email-marketing/ai/write",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingAiDraft | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingAiDraft.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = Error.from_dict(response.json())

        return response_402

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
) -> Response[EmailMarketingAiDraft | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingAiWriteRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingAiDraft | Error]:
    """Write a draft campaign email from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, paid by the organisation's own
    provider key, its credit balance or its included AI allowance, and listed on the AI spend page as
    "Writing campaign emails". Returns two subject lines (for an A/B test), a preheader and a sanitised
    HTML body in the requested language; nothing is saved, the editor fills the campaign and the
    customer saves it. Refused with `402` while the account is on hold or there is no AI allowance left,
    and `422` with a `failure` object (provider outage, a problem with the customer's own key, or ours)
    when the model call fails. Nothing is charged for a failed call.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingAiWriteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingAiDraft | Error]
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
    body: EmailMarketingAiWriteRequest,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingAiDraft | Error | None:
    """Write a draft campaign email from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, paid by the organisation's own
    provider key, its credit balance or its included AI allowance, and listed on the AI spend page as
    "Writing campaign emails". Returns two subject lines (for an A/B test), a preheader and a sanitised
    HTML body in the requested language; nothing is saved, the editor fills the campaign and the
    customer saves it. Refused with `402` while the account is on hold or there is no AI allowance left,
    and `422` with a `failure` object (provider outage, a problem with the customer's own key, or ours)
    when the model call fails. Nothing is charged for a failed call.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingAiWriteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingAiDraft | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingAiWriteRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingAiDraft | Error]:
    """Write a draft campaign email from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, paid by the organisation's own
    provider key, its credit balance or its included AI allowance, and listed on the AI spend page as
    "Writing campaign emails". Returns two subject lines (for an A/B test), a preheader and a sanitised
    HTML body in the requested language; nothing is saved, the editor fills the campaign and the
    customer saves it. Refused with `402` while the account is on hold or there is no AI allowance left,
    and `422` with a `failure` object (provider outage, a problem with the customer's own key, or ours)
    when the model call fails. Nothing is charged for a failed call.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingAiWriteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingAiDraft | Error]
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
    body: EmailMarketingAiWriteRequest,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingAiDraft | Error | None:
    """Write a draft campaign email from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, paid by the organisation's own
    provider key, its credit balance or its included AI allowance, and listed on the AI spend page as
    "Writing campaign emails". Returns two subject lines (for an A/B test), a preheader and a sanitised
    HTML body in the requested language; nothing is saved, the editor fills the campaign and the
    customer saves it. Refused with `402` while the account is on hold or there is no AI allowance left,
    and `422` with a `failure` object (provider outage, a problem with the customer's own key, or ours)
    when the model call fails. Nothing is charged for a failed call.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingAiWriteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingAiDraft | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
