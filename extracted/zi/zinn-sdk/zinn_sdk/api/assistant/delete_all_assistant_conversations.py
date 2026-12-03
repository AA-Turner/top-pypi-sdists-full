from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.assistant_conversations_deleted import AssistantConversationsDeleted
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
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
        "method": "delete",
        "url": "/v1/assistant/conversations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AssistantConversationsDeleted | Error | None:
    if response.status_code == 200:
        response_200 = AssistantConversationsDeleted.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AssistantConversationsDeleted | Error]:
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
) -> Response[AssistantConversationsDeleted | Error]:
    """Delete all of your own conversations in one organization.

     "Delete all" (P4-129). ⛔ Removes only **your own** conversations in **one** organization: a
    colleague's threads and your threads in other organizations are kept. The organization resolves as
    it does for `POST`: `org_id` is required when you can act in more than one, and an `org_id` you
    cannot act in is refused. A real delete, cascading to the turns; it cannot be undone. One audit row
    (`assistant.conversations_deleted`) names every conversation removed. Requires `tickets.reply`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistantConversationsDeleted | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AssistantConversationsDeleted | Error | None:
    """Delete all of your own conversations in one organization.

     "Delete all" (P4-129). ⛔ Removes only **your own** conversations in **one** organization: a
    colleague's threads and your threads in other organizations are kept. The organization resolves as
    it does for `POST`: `org_id` is required when you can act in more than one, and an `org_id` you
    cannot act in is refused. A real delete, cascading to the turns; it cannot be undone. One audit row
    (`assistant.conversations_deleted`) names every conversation removed. Requires `tickets.reply`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistantConversationsDeleted | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[AssistantConversationsDeleted | Error]:
    """Delete all of your own conversations in one organization.

     "Delete all" (P4-129). ⛔ Removes only **your own** conversations in **one** organization: a
    colleague's threads and your threads in other organizations are kept. The organization resolves as
    it does for `POST`: `org_id` is required when you can act in more than one, and an `org_id` you
    cannot act in is refused. A real delete, cascading to the turns; it cannot be undone. One audit row
    (`assistant.conversations_deleted`) names every conversation removed. Requires `tickets.reply`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistantConversationsDeleted | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> AssistantConversationsDeleted | Error | None:
    """Delete all of your own conversations in one organization.

     "Delete all" (P4-129). ⛔ Removes only **your own** conversations in **one** organization: a
    colleague's threads and your threads in other organizations are kept. The organization resolves as
    it does for `POST`: `org_id` is required when you can act in more than one, and an `org_id` you
    cannot act in is refused. A real delete, cascading to the turns; it cannot be undone. One audit row
    (`assistant.conversations_deleted`) names every conversation removed. Requires `tickets.reply`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistantConversationsDeleted | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
