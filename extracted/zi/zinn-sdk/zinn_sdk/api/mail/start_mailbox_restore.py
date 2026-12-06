from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox_restore import MailboxRestore
from ...models.mailbox_restore_create import MailboxRestoreCreate
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
    *,
    body: MailboxRestoreCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/mailboxes/{mailbox_id}/restores".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailboxRestore | None:
    if response.status_code == 201:
        response_201 = MailboxRestore.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailboxRestore]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxRestoreCreate,
) -> Response[Error | MailboxRestore]:
    """Restore this mailbox from a backup, into a side folder.

     Copies the mailbox as it stood at one listed backup (`point`, from `listMailboxRestorePoints`) into
    `Restored <date> UTC/<folder>` beside the live folders, Trash included. Nothing in a live folder is
    overwritten or deleted, and a message already in the restore folder is never copied twice. A point
    that is not listed is refused (`422`); one restore at a time per mailbox (`409`); only mailboxes on
    our own mail service. Included with the mailbox, no charge. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRestoreCreate): Body for `startMailboxRestore`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxRestore]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxRestoreCreate,
) -> Error | MailboxRestore | None:
    """Restore this mailbox from a backup, into a side folder.

     Copies the mailbox as it stood at one listed backup (`point`, from `listMailboxRestorePoints`) into
    `Restored <date> UTC/<folder>` beside the live folders, Trash included. Nothing in a live folder is
    overwritten or deleted, and a message already in the restore folder is never copied twice. A point
    that is not listed is refused (`422`); one restore at a time per mailbox (`409`); only mailboxes on
    our own mail service. Included with the mailbox, no charge. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRestoreCreate): Body for `startMailboxRestore`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxRestore
    """

    return sync_detailed(
        mailbox_id=mailbox_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxRestoreCreate,
) -> Response[Error | MailboxRestore]:
    """Restore this mailbox from a backup, into a side folder.

     Copies the mailbox as it stood at one listed backup (`point`, from `listMailboxRestorePoints`) into
    `Restored <date> UTC/<folder>` beside the live folders, Trash included. Nothing in a live folder is
    overwritten or deleted, and a message already in the restore folder is never copied twice. A point
    that is not listed is refused (`422`); one restore at a time per mailbox (`409`); only mailboxes on
    our own mail service. Included with the mailbox, no charge. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRestoreCreate): Body for `startMailboxRestore`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxRestore]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxRestoreCreate,
) -> Error | MailboxRestore | None:
    """Restore this mailbox from a backup, into a side folder.

     Copies the mailbox as it stood at one listed backup (`point`, from `listMailboxRestorePoints`) into
    `Restored <date> UTC/<folder>` beside the live folders, Trash included. Nothing in a live folder is
    overwritten or deleted, and a message already in the restore folder is never copied twice. A point
    that is not listed is refused (`422`); one restore at a time per mailbox (`409`); only mailboxes on
    our own mail service. Included with the mailbox, no charge. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRestoreCreate): Body for `startMailboxRestore`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxRestore
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
            body=body,
        )
    ).parsed
