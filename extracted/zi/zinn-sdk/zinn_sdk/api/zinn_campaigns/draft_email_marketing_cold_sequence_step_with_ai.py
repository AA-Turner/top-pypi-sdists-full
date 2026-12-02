from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_step_ai_draft import EmailMarketingColdStepAiDraft
from ...models.email_marketing_cold_step_ai_draft_request import EmailMarketingColdStepAiDraftRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sequence_id: UUID,
    *,
    body: EmailMarketingColdStepAiDraftRequest,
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
        "url": "/v1/email-marketing/cold/sequences/{sequence_id}/steps/ai-draft".format(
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
) -> EmailMarketingColdStepAiDraft | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdStepAiDraft.from_dict(response.json())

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
) -> Response[EmailMarketingColdStepAiDraft | Error]:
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
    body: EmailMarketingColdStepAiDraftRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdStepAiDraft | Error]:
    """Write one cold sequence step (1-5 variants) from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, billed exactly like the
    Campaigns writer ("Writing campaign emails" on the AI spend page): the organisation's own provider
    key, its credit balance or its included AI allowance. Returns 1-5 plain-text variants (A-E), each a
    subject and a body, in the requested language, using the organisation's brand kit. A follow-up step
    (`follow_up: true`) may leave the subject empty so it replies in the same thread. Nothing is saved:
    the step editor fills empty fields and asks before replacing text the customer typed. Refused with
    `402` while the account is on hold or there is no AI allowance left, and `422` with a `failure`
    object (provider outage, a problem with the customer's own key, or ours) when the model call fails.
    Nothing is charged for a failed call.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdStepAiDraftRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdStepAiDraft | Error]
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
    body: EmailMarketingColdStepAiDraftRequest,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdStepAiDraft | Error | None:
    """Write one cold sequence step (1-5 variants) from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, billed exactly like the
    Campaigns writer ("Writing campaign emails" on the AI spend page): the organisation's own provider
    key, its credit balance or its included AI allowance. Returns 1-5 plain-text variants (A-E), each a
    subject and a body, in the requested language, using the organisation's brand kit. A follow-up step
    (`follow_up: true`) may leave the subject empty so it replies in the same thread. Nothing is saved:
    the step editor fills empty fields and asks before replacing text the customer typed. Refused with
    `402` while the account is on hold or there is no AI allowance left, and `422` with a `failure`
    object (provider outage, a problem with the customer's own key, or ours) when the model call fails.
    Nothing is charged for a failed call.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdStepAiDraftRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdStepAiDraft | Error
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
    body: EmailMarketingColdStepAiDraftRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdStepAiDraft | Error]:
    """Write one cold sequence step (1-5 variants) from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, billed exactly like the
    Campaigns writer ("Writing campaign emails" on the AI spend page): the organisation's own provider
    key, its credit balance or its included AI allowance. Returns 1-5 plain-text variants (A-E), each a
    subject and a body, in the requested language, using the organisation's brand kit. A follow-up step
    (`follow_up: true`) may leave the subject empty so it replies in the same thread. Nothing is saved:
    the step editor fills empty fields and asks before replacing text the customer typed. Refused with
    `402` while the account is on hold or there is no AI allowance left, and `422` with a `failure`
    object (provider outage, a problem with the customer's own key, or ours) when the model call fails.
    Nothing is charged for a failed call.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdStepAiDraftRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdStepAiDraft | Error]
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
    body: EmailMarketingColdStepAiDraftRequest,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdStepAiDraft | Error | None:
    """Write one cold sequence step (1-5 variants) from a short brief with Zinn® AI.

     Gated on `email_marketing.manage`. One model call during the request, billed exactly like the
    Campaigns writer ("Writing campaign emails" on the AI spend page): the organisation's own provider
    key, its credit balance or its included AI allowance. Returns 1-5 plain-text variants (A-E), each a
    subject and a body, in the requested language, using the organisation's brand kit. A follow-up step
    (`follow_up: true`) may leave the subject empty so it replies in the same thread. Nothing is saved:
    the step editor fills empty fields and asks before replacing text the customer typed. Refused with
    `402` while the account is on hold or there is no AI allowance left, and `422` with a `failure`
    object (provider outage, a problem with the customer's own key, or ours) when the model call fails.
    Nothing is charged for a failed call.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdStepAiDraftRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdStepAiDraft | Error
    """

    return (
        await asyncio_detailed(
            sequence_id=sequence_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
