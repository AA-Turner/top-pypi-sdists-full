from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fix_queue_item import FixQueueItem
from ...models.move_fix_queue_item_body import MoveFixQueueItemBody
from ...types import Response


def _get_kwargs(
    row_id: UUID,
    *,
    body: MoveFixQueueItemBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ops/fix-queue/{row_id}/move".format(
            row_id=quote(str(row_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | FixQueueItem | None:
    if response.status_code == 200:
        response_200 = FixQueueItem.from_dict(response.json())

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
) -> Response[Error | FixQueueItem]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    row_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MoveFixQueueItemBody,
) -> Response[Error | FixQueueItem]:
    """Claim a fix-queue item, mark it fixed, ask the owner, or close it as a duplicate.

     docs/1001 §6a. `claim` takes an open item; `fixed` needs the known fix recorded for a
    log-review item (`recordKnownFix`), or a note naming the fix for a ticket item;
    `needs_owner` needs the question in `note`; `duplicate` needs `duplicate_of`, the id of
    the item that stays: a different item that is still open and has the same source and the
    same ticket. The moved item closes as `duplicate`; the named item is not changed. A
    missing, unknown or foreign `duplicate_of` is a 422 that changes nothing; a closed
    `duplicate_of`, or an item that already moved, is a 409 (re-read and retry). Nothing
    is sent to a customer. Audited (`ops.fix_queue.moved`, naming both ids). Staff only
    (`fleet.manage`, the fixer's write key: a move changes the queue, so the read key
    `ops.deploys.read` that lists it is refused with 403).

    Args:
        row_id (UUID):
        body (MoveFixQueueItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FixQueueItem]
    """

    kwargs = _get_kwargs(
        row_id=row_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    row_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MoveFixQueueItemBody,
) -> Error | FixQueueItem | None:
    """Claim a fix-queue item, mark it fixed, ask the owner, or close it as a duplicate.

     docs/1001 §6a. `claim` takes an open item; `fixed` needs the known fix recorded for a
    log-review item (`recordKnownFix`), or a note naming the fix for a ticket item;
    `needs_owner` needs the question in `note`; `duplicate` needs `duplicate_of`, the id of
    the item that stays: a different item that is still open and has the same source and the
    same ticket. The moved item closes as `duplicate`; the named item is not changed. A
    missing, unknown or foreign `duplicate_of` is a 422 that changes nothing; a closed
    `duplicate_of`, or an item that already moved, is a 409 (re-read and retry). Nothing
    is sent to a customer. Audited (`ops.fix_queue.moved`, naming both ids). Staff only
    (`fleet.manage`, the fixer's write key: a move changes the queue, so the read key
    `ops.deploys.read` that lists it is refused with 403).

    Args:
        row_id (UUID):
        body (MoveFixQueueItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FixQueueItem
    """

    return sync_detailed(
        row_id=row_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    row_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MoveFixQueueItemBody,
) -> Response[Error | FixQueueItem]:
    """Claim a fix-queue item, mark it fixed, ask the owner, or close it as a duplicate.

     docs/1001 §6a. `claim` takes an open item; `fixed` needs the known fix recorded for a
    log-review item (`recordKnownFix`), or a note naming the fix for a ticket item;
    `needs_owner` needs the question in `note`; `duplicate` needs `duplicate_of`, the id of
    the item that stays: a different item that is still open and has the same source and the
    same ticket. The moved item closes as `duplicate`; the named item is not changed. A
    missing, unknown or foreign `duplicate_of` is a 422 that changes nothing; a closed
    `duplicate_of`, or an item that already moved, is a 409 (re-read and retry). Nothing
    is sent to a customer. Audited (`ops.fix_queue.moved`, naming both ids). Staff only
    (`fleet.manage`, the fixer's write key: a move changes the queue, so the read key
    `ops.deploys.read` that lists it is refused with 403).

    Args:
        row_id (UUID):
        body (MoveFixQueueItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FixQueueItem]
    """

    kwargs = _get_kwargs(
        row_id=row_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    row_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MoveFixQueueItemBody,
) -> Error | FixQueueItem | None:
    """Claim a fix-queue item, mark it fixed, ask the owner, or close it as a duplicate.

     docs/1001 §6a. `claim` takes an open item; `fixed` needs the known fix recorded for a
    log-review item (`recordKnownFix`), or a note naming the fix for a ticket item;
    `needs_owner` needs the question in `note`; `duplicate` needs `duplicate_of`, the id of
    the item that stays: a different item that is still open and has the same source and the
    same ticket. The moved item closes as `duplicate`; the named item is not changed. A
    missing, unknown or foreign `duplicate_of` is a 422 that changes nothing; a closed
    `duplicate_of`, or an item that already moved, is a 409 (re-read and retry). Nothing
    is sent to a customer. Audited (`ops.fix_queue.moved`, naming both ids). Staff only
    (`fleet.manage`, the fixer's write key: a move changes the queue, so the read key
    `ops.deploys.read` that lists it is refused with 403).

    Args:
        row_id (UUID):
        body (MoveFixQueueItemBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FixQueueItem
    """

    return (
        await asyncio_detailed(
            row_id=row_id,
            client=client,
            body=body,
        )
    ).parsed
