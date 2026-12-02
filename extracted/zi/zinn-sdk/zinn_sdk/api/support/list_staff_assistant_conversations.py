from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_staff_assistant_conversations_escalated import ListStaffAssistantConversationsEscalated
from ...models.list_staff_assistant_conversations_response_200 import ListStaffAssistantConversationsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    escalated: ListStaffAssistantConversationsEscalated | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_user_id: str | Unset = UNSET
    if not isinstance(user_id, Unset):
        json_user_id = str(user_id)
    params["user_id"] = json_user_id

    json_escalated: str | Unset = UNSET
    if not isinstance(escalated, Unset):
        json_escalated = escalated.value

    params["escalated"] = json_escalated

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/assistant/conversations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListStaffAssistantConversationsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListStaffAssistantConversationsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListStaffAssistantConversationsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    escalated: ListStaffAssistantConversationsEscalated | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListStaffAssistantConversationsResponse200]:
    """Staff — every tenant's assistant conversations, as metadata.

     ⚖️ **Owner ruling 2026-08-24: staff may always read a customer's assistant conversation, with 90-day
    retention.** That reverses the surface's original design, which deliberately had no staff mirror at
    all; both docstrings record the reversal rather than quietly disagreeing.

    This endpoint returns **titles, counts and timestamps** — the same shape a ticket queue shows — and
    is **not** audited. Reading one conversation (`GET
    /v1/admin/assistant/conversations/{conversationId}`) returns the customer's own words and **is**
    audited, every time. ⛔ The split is what makes the audit trail worth reading: a log with a row for
    every page of a queue is a log nobody can search. Requires staff `tickets.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        escalated (ListStaffAssistantConversationsEscalated | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListStaffAssistantConversationsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        user_id=user_id,
        escalated=escalated,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    escalated: ListStaffAssistantConversationsEscalated | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListStaffAssistantConversationsResponse200 | None:
    """Staff — every tenant's assistant conversations, as metadata.

     ⚖️ **Owner ruling 2026-08-24: staff may always read a customer's assistant conversation, with 90-day
    retention.** That reverses the surface's original design, which deliberately had no staff mirror at
    all; both docstrings record the reversal rather than quietly disagreeing.

    This endpoint returns **titles, counts and timestamps** — the same shape a ticket queue shows — and
    is **not** audited. Reading one conversation (`GET
    /v1/admin/assistant/conversations/{conversationId}`) returns the customer's own words and **is**
    audited, every time. ⛔ The split is what makes the audit trail worth reading: a log with a row for
    every page of a queue is a log nobody can search. Requires staff `tickets.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        escalated (ListStaffAssistantConversationsEscalated | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListStaffAssistantConversationsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        user_id=user_id,
        escalated=escalated,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    escalated: ListStaffAssistantConversationsEscalated | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | ListStaffAssistantConversationsResponse200]:
    """Staff — every tenant's assistant conversations, as metadata.

     ⚖️ **Owner ruling 2026-08-24: staff may always read a customer's assistant conversation, with 90-day
    retention.** That reverses the surface's original design, which deliberately had no staff mirror at
    all; both docstrings record the reversal rather than quietly disagreeing.

    This endpoint returns **titles, counts and timestamps** — the same shape a ticket queue shows — and
    is **not** audited. Reading one conversation (`GET
    /v1/admin/assistant/conversations/{conversationId}`) returns the customer's own words and **is**
    audited, every time. ⛔ The split is what makes the audit trail worth reading: a log with a row for
    every page of a queue is a log nobody can search. Requires staff `tickets.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        escalated (ListStaffAssistantConversationsEscalated | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListStaffAssistantConversationsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        user_id=user_id,
        escalated=escalated,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    user_id: UUID | Unset = UNSET,
    escalated: ListStaffAssistantConversationsEscalated | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | ListStaffAssistantConversationsResponse200 | None:
    """Staff — every tenant's assistant conversations, as metadata.

     ⚖️ **Owner ruling 2026-08-24: staff may always read a customer's assistant conversation, with 90-day
    retention.** That reverses the surface's original design, which deliberately had no staff mirror at
    all; both docstrings record the reversal rather than quietly disagreeing.

    This endpoint returns **titles, counts and timestamps** — the same shape a ticket queue shows — and
    is **not** audited. Reading one conversation (`GET
    /v1/admin/assistant/conversations/{conversationId}`) returns the customer's own words and **is**
    audited, every time. ⛔ The split is what makes the audit trail worth reading: a log with a row for
    every page of a queue is a log nobody can search. Requires staff `tickets.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        escalated (ListStaffAssistantConversationsEscalated | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListStaffAssistantConversationsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            user_id=user_id,
            escalated=escalated,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
