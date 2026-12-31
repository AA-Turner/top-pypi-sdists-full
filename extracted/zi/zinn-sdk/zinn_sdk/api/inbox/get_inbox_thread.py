from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_inbox_thread_folder import GetInboxThreadFolder
from ...models.inbox_thread_detail import InboxThreadDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    thread_key: str,
    *,
    org_id: UUID | Unset = UNSET,
    folder: GetInboxThreadFolder | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_folder: str | Unset = UNSET
    if not isinstance(folder, Unset):
        json_folder = folder.value

    params["folder"] = json_folder

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/inbox/threads/{thread_key}".format(
            thread_key=quote(str(thread_key), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InboxThreadDetail | None:
    if response.status_code == 200:
        response_200 = InboxThreadDetail.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | InboxThreadDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    thread_key: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    folder: GetInboxThreadFolder | Unset = UNSET,
) -> Response[Error | InboxThreadDetail]:
    """One conversation, oldest message first.

     One thread with its messages in order. Reading a thread does not mark it read — that is a separate,
    explicit call.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        folder (GetInboxThreadFolder | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InboxThreadDetail]
    """

    kwargs = _get_kwargs(
        thread_key=thread_key,
        org_id=org_id,
        folder=folder,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    thread_key: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    folder: GetInboxThreadFolder | Unset = UNSET,
) -> Error | InboxThreadDetail | None:
    """One conversation, oldest message first.

     One thread with its messages in order. Reading a thread does not mark it read — that is a separate,
    explicit call.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        folder (GetInboxThreadFolder | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InboxThreadDetail
    """

    return sync_detailed(
        thread_key=thread_key,
        client=client,
        org_id=org_id,
        folder=folder,
    ).parsed


async def asyncio_detailed(
    thread_key: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    folder: GetInboxThreadFolder | Unset = UNSET,
) -> Response[Error | InboxThreadDetail]:
    """One conversation, oldest message first.

     One thread with its messages in order. Reading a thread does not mark it read — that is a separate,
    explicit call.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        folder (GetInboxThreadFolder | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InboxThreadDetail]
    """

    kwargs = _get_kwargs(
        thread_key=thread_key,
        org_id=org_id,
        folder=folder,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    thread_key: str,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    folder: GetInboxThreadFolder | Unset = UNSET,
) -> Error | InboxThreadDetail | None:
    """One conversation, oldest message first.

     One thread with its messages in order. Reading a thread does not mark it read — that is a separate,
    explicit call.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        folder (GetInboxThreadFolder | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InboxThreadDetail
    """

    return (
        await asyncio_detailed(
            thread_key=thread_key,
            client=client,
            org_id=org_id,
            folder=folder,
        )
    ).parsed
