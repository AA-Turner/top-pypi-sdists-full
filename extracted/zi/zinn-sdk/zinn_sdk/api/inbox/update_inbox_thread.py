from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.inbox_update_result import InboxUpdateResult
from ...models.update_inbox_thread_body import UpdateInboxThreadBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    thread_key: str,
    *,
    body: UpdateInboxThreadBody,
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
        "url": "/v1/inbox/threads/{thread_key}".format(
            thread_key=quote(str(thread_key), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InboxUpdateResult | None:
    if response.status_code == 200:
        response_200 = InboxUpdateResult.from_dict(response.json())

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
) -> Response[Error | InboxUpdateResult]:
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
    body: UpdateInboxThreadBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | InboxUpdateResult]:
    """Mark a conversation read, or archive it.

     A POST and not a GET, because a read receipt is a write — a GET that mutates is one a prefetcher, a
    crawler or the back button fires on the customer's behalf.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateInboxThreadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InboxUpdateResult]
    """

    kwargs = _get_kwargs(
        thread_key=thread_key,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    thread_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateInboxThreadBody,
    org_id: UUID | Unset = UNSET,
) -> Error | InboxUpdateResult | None:
    """Mark a conversation read, or archive it.

     A POST and not a GET, because a read receipt is a write — a GET that mutates is one a prefetcher, a
    crawler or the back button fires on the customer's behalf.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateInboxThreadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InboxUpdateResult
    """

    return sync_detailed(
        thread_key=thread_key,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    thread_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateInboxThreadBody,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | InboxUpdateResult]:
    """Mark a conversation read, or archive it.

     A POST and not a GET, because a read receipt is a write — a GET that mutates is one a prefetcher, a
    crawler or the back button fires on the customer's behalf.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateInboxThreadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InboxUpdateResult]
    """

    kwargs = _get_kwargs(
        thread_key=thread_key,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    thread_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: UpdateInboxThreadBody,
    org_id: UUID | Unset = UNSET,
) -> Error | InboxUpdateResult | None:
    """Mark a conversation read, or archive it.

     A POST and not a GET, because a read receipt is a write — a GET that mutates is one a prefetcher, a
    crawler or the back button fires on the customer's behalf.

    Args:
        thread_key (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UpdateInboxThreadBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InboxUpdateResult
    """

    return (
        await asyncio_detailed(
            thread_key=thread_key,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
