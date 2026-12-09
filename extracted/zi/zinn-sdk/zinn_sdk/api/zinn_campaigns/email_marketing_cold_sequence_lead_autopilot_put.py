from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cold_lead_autopilot import ColdLeadAutopilot
from ...models.cold_lead_autopilot_input import ColdLeadAutopilotInput
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    sequence_id: UUID,
    *,
    body: ColdLeadAutopilotInput,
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
        "method": "put",
        "url": "/v1/email-marketing/cold/sequences/{sequence_id}/lead-autopilot".format(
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
) -> ColdLeadAutopilot | Error | None:
    if response.status_code == 200:
        response_200 = ColdLeadAutopilot.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ColdLeadAutopilot | Error]:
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
    body: ColdLeadAutopilotInput,
    org_id: UUID | Unset = UNSET,
) -> Response[ColdLeadAutopilot | Error]:
    """Create or replace the sequence's lead autopilot.

     Gated on `email_marketing.manage`. Once per UTC day it buys at most `daily_cap_minor` (USD cents) of
    store leads matching the saved search, minus every address the organisation already bought, already
    has as a Cold Outreach contact or has on its do-not-contact list (all removed BEFORE any charge),
    and enrols them in the sequence. With `use_live_find` it spends what is left of the cap on ONE Live
    Find order a day (the saved search's first country and niche, deduped the same way; only delivered
    leads are charged). A same-day rerun never buys again. A changed setting runs at the next tick.
    Skipped while the account is not in good standing (resumes by itself). `409` when the sequence is
    completed.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ColdLeadAutopilotInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ColdLeadAutopilot | Error]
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
    body: ColdLeadAutopilotInput,
    org_id: UUID | Unset = UNSET,
) -> ColdLeadAutopilot | Error | None:
    """Create or replace the sequence's lead autopilot.

     Gated on `email_marketing.manage`. Once per UTC day it buys at most `daily_cap_minor` (USD cents) of
    store leads matching the saved search, minus every address the organisation already bought, already
    has as a Cold Outreach contact or has on its do-not-contact list (all removed BEFORE any charge),
    and enrols them in the sequence. With `use_live_find` it spends what is left of the cap on ONE Live
    Find order a day (the saved search's first country and niche, deduped the same way; only delivered
    leads are charged). A same-day rerun never buys again. A changed setting runs at the next tick.
    Skipped while the account is not in good standing (resumes by itself). `409` when the sequence is
    completed.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ColdLeadAutopilotInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ColdLeadAutopilot | Error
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
    body: ColdLeadAutopilotInput,
    org_id: UUID | Unset = UNSET,
) -> Response[ColdLeadAutopilot | Error]:
    """Create or replace the sequence's lead autopilot.

     Gated on `email_marketing.manage`. Once per UTC day it buys at most `daily_cap_minor` (USD cents) of
    store leads matching the saved search, minus every address the organisation already bought, already
    has as a Cold Outreach contact or has on its do-not-contact list (all removed BEFORE any charge),
    and enrols them in the sequence. With `use_live_find` it spends what is left of the cap on ONE Live
    Find order a day (the saved search's first country and niche, deduped the same way; only delivered
    leads are charged). A same-day rerun never buys again. A changed setting runs at the next tick.
    Skipped while the account is not in good standing (resumes by itself). `409` when the sequence is
    completed.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ColdLeadAutopilotInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ColdLeadAutopilot | Error]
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
    body: ColdLeadAutopilotInput,
    org_id: UUID | Unset = UNSET,
) -> ColdLeadAutopilot | Error | None:
    """Create or replace the sequence's lead autopilot.

     Gated on `email_marketing.manage`. Once per UTC day it buys at most `daily_cap_minor` (USD cents) of
    store leads matching the saved search, minus every address the organisation already bought, already
    has as a Cold Outreach contact or has on its do-not-contact list (all removed BEFORE any charge),
    and enrols them in the sequence. With `use_live_find` it spends what is left of the cap on ONE Live
    Find order a day (the saved search's first country and niche, deduped the same way; only delivered
    leads are charged). A same-day rerun never buys again. A changed setting runs at the next tick.
    Skipped while the account is not in good standing (resumes by itself). `409` when the sequence is
    completed.

    Args:
        sequence_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ColdLeadAutopilotInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ColdLeadAutopilot | Error
    """

    return (
        await asyncio_detailed(
            sequence_id=sequence_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
