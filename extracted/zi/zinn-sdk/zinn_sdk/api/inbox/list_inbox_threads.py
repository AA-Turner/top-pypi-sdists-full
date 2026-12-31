from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_inbox_threads_folder import ListInboxThreadsFolder
from ...models.list_inbox_threads_kind import ListInboxThreadsKind
from ...models.list_inbox_threads_response_200 import ListInboxThreadsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    kind: ListInboxThreadsKind | Unset = UNSET,
    folder: ListInboxThreadsFolder | Unset = UNSET,
    limit: int | Unset = UNSET,
    offset: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_folder: str | Unset = UNSET
    if not isinstance(folder, Unset):
        json_folder = folder.value

    params["folder"] = json_folder

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/inbox/threads",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListInboxThreadsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListInboxThreadsResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListInboxThreadsResponse200]:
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
    kind: ListInboxThreadsKind | Unset = UNSET,
    folder: ListInboxThreadsFolder | Unset = UNSET,
    limit: int | Unset = UNSET,
    offset: int | Unset = UNSET,
) -> Response[Error | ListInboxThreadsResponse200]:
    """The inbox — one row per conversation, newest first.

     The signed-in person's message threads, newest activity first: campaign messages, support- ticket
    replies and account notifications in one stream.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListInboxThreadsKind | Unset):
        folder (ListInboxThreadsFolder | Unset):
        limit (int | Unset):
        offset (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListInboxThreadsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        kind=kind,
        folder=folder,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    kind: ListInboxThreadsKind | Unset = UNSET,
    folder: ListInboxThreadsFolder | Unset = UNSET,
    limit: int | Unset = UNSET,
    offset: int | Unset = UNSET,
) -> Error | ListInboxThreadsResponse200 | None:
    """The inbox — one row per conversation, newest first.

     The signed-in person's message threads, newest activity first: campaign messages, support- ticket
    replies and account notifications in one stream.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListInboxThreadsKind | Unset):
        folder (ListInboxThreadsFolder | Unset):
        limit (int | Unset):
        offset (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListInboxThreadsResponse200
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        kind=kind,
        folder=folder,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    kind: ListInboxThreadsKind | Unset = UNSET,
    folder: ListInboxThreadsFolder | Unset = UNSET,
    limit: int | Unset = UNSET,
    offset: int | Unset = UNSET,
) -> Response[Error | ListInboxThreadsResponse200]:
    """The inbox — one row per conversation, newest first.

     The signed-in person's message threads, newest activity first: campaign messages, support- ticket
    replies and account notifications in one stream.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListInboxThreadsKind | Unset):
        folder (ListInboxThreadsFolder | Unset):
        limit (int | Unset):
        offset (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListInboxThreadsResponse200]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        kind=kind,
        folder=folder,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    kind: ListInboxThreadsKind | Unset = UNSET,
    folder: ListInboxThreadsFolder | Unset = UNSET,
    limit: int | Unset = UNSET,
    offset: int | Unset = UNSET,
) -> Error | ListInboxThreadsResponse200 | None:
    """The inbox — one row per conversation, newest first.

     The signed-in person's message threads, newest activity first: campaign messages, support- ticket
    replies and account notifications in one stream.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListInboxThreadsKind | Unset):
        folder (ListInboxThreadsFolder | Unset):
        limit (int | Unset):
        offset (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListInboxThreadsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            kind=kind,
            folder=folder,
            limit=limit,
            offset=offset,
        )
    ).parsed
