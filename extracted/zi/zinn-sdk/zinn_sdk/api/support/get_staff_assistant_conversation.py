from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.staff_assistant_conversation_detail import StaffAssistantConversationDetail
from ...types import Response


def _get_kwargs(
    conversation_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/assistant/conversations/{conversation_id}".format(
            conversation_id=quote(str(conversation_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffAssistantConversationDetail | None:
    if response.status_code == 200:
        response_200 = StaffAssistantConversationDetail.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StaffAssistantConversationDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StaffAssistantConversationDetail]:
    """Staff — read one customer's conversation in full. **Audited.**

     ⛔⛔ **Every call writes an `assistant.conversation_read` audit row** naming the staff member, the
    customer's organization and the conversation — before the response is built, so a read that fails
    half-way still leaves a trace. There is no way to read a thread without that record existing, and
    that is deliberate: these are customers' own words about their own businesses.

    ⛔ **Read-only. There is no reply, append or delete on this surface.** A staff member who wants to
    help replies on the **ticket**, which has assignment, an SLA and a customer-visible thread. Speaking
    into a chat the customer believes is between them and an assistant is a different product with a
    different consent story. Requires staff `tickets.view`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffAssistantConversationDetail]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StaffAssistantConversationDetail | None:
    """Staff — read one customer's conversation in full. **Audited.**

     ⛔⛔ **Every call writes an `assistant.conversation_read` audit row** naming the staff member, the
    customer's organization and the conversation — before the response is built, so a read that fails
    half-way still leaves a trace. There is no way to read a thread without that record existing, and
    that is deliberate: these are customers' own words about their own businesses.

    ⛔ **Read-only. There is no reply, append or delete on this surface.** A staff member who wants to
    help replies on the **ticket**, which has assignment, an SLA and a customer-visible thread. Speaking
    into a chat the customer believes is between them and an assistant is a different product with a
    different consent story. Requires staff `tickets.view`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffAssistantConversationDetail
    """

    return sync_detailed(
        conversation_id=conversation_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StaffAssistantConversationDetail]:
    """Staff — read one customer's conversation in full. **Audited.**

     ⛔⛔ **Every call writes an `assistant.conversation_read` audit row** naming the staff member, the
    customer's organization and the conversation — before the response is built, so a read that fails
    half-way still leaves a trace. There is no way to read a thread without that record existing, and
    that is deliberate: these are customers' own words about their own businesses.

    ⛔ **Read-only. There is no reply, append or delete on this surface.** A staff member who wants to
    help replies on the **ticket**, which has assignment, an SLA and a customer-visible thread. Speaking
    into a chat the customer believes is between them and an assistant is a different product with a
    different consent story. Requires staff `tickets.view`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffAssistantConversationDetail]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StaffAssistantConversationDetail | None:
    """Staff — read one customer's conversation in full. **Audited.**

     ⛔⛔ **Every call writes an `assistant.conversation_read` audit row** naming the staff member, the
    customer's organization and the conversation — before the response is built, so a read that fails
    half-way still leaves a trace. There is no way to read a thread without that record existing, and
    that is deliberate: these are customers' own words about their own businesses.

    ⛔ **Read-only. There is no reply, append or delete on this surface.** A staff member who wants to
    help replies on the **ticket**, which has assignment, an SLA and a customer-visible thread. Speaking
    into a chat the customer believes is between them and an assistant is a different product with a
    different consent story. Requires staff `tickets.view`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffAssistantConversationDetail
    """

    return (
        await asyncio_detailed(
            conversation_id=conversation_id,
            client=client,
        )
    ).parsed
