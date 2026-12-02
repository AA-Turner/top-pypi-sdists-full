from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox import Mailbox
from ...models.mailbox_rename import MailboxRename
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
    *,
    body: MailboxRename,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/mailboxes/{mailbox_id}/rename".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Mailbox | None:
    if response.status_code == 200:
        response_200 = Mailbox.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Mailbox]:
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
    body: MailboxRename,
) -> Response[Error | Mailbox]:
    """Change a mailbox's address, keeping the mail in it.

     Changes the local part — `sales@example.com` becomes `hello@example.com` — with every message
    already in the mailbox intact.

    ⚖️ Part of the owner's 2026-08-16 ruling that a domain owner must be able to *"create the mailboxes
    easily and manage them in full"*.

    **A POST to a sub-resource rather than a field on `updateMailbox`, deliberately.** A rename moves
    where mail is delivered; a quota edit does not. Sharing a body would let a mistyped field change a
    customer's address as a side effect of resizing their mailbox, and would make the two
    indistinguishable in the audit log.

    ⛔ **The engine reads the mailbox back from the backend and refuses if the address did not actually
    change**, rather than trusting the backend's success response. It never falls back to create-then-
    delete: that would "work" on screen and silently destroy every stored message.

    `409` when the target address already exists on the domain; `422` for a mailbox that has not
    finished provisioning, and for the `system_managed` address the site sends from. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRename): The new local part for `renameMailbox`. Deliberately a body of its
            own rather than a field on `MailboxUpdate` — a rename moves where mail is delivered and a
            resize does not, and one body for both would make them indistinguishable in the audit log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Mailbox]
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
    body: MailboxRename,
) -> Error | Mailbox | None:
    """Change a mailbox's address, keeping the mail in it.

     Changes the local part — `sales@example.com` becomes `hello@example.com` — with every message
    already in the mailbox intact.

    ⚖️ Part of the owner's 2026-08-16 ruling that a domain owner must be able to *"create the mailboxes
    easily and manage them in full"*.

    **A POST to a sub-resource rather than a field on `updateMailbox`, deliberately.** A rename moves
    where mail is delivered; a quota edit does not. Sharing a body would let a mistyped field change a
    customer's address as a side effect of resizing their mailbox, and would make the two
    indistinguishable in the audit log.

    ⛔ **The engine reads the mailbox back from the backend and refuses if the address did not actually
    change**, rather than trusting the backend's success response. It never falls back to create-then-
    delete: that would "work" on screen and silently destroy every stored message.

    `409` when the target address already exists on the domain; `422` for a mailbox that has not
    finished provisioning, and for the `system_managed` address the site sends from. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRename): The new local part for `renameMailbox`. Deliberately a body of its
            own rather than a field on `MailboxUpdate` — a rename moves where mail is delivered and a
            resize does not, and one body for both would make them indistinguishable in the audit log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Mailbox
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
    body: MailboxRename,
) -> Response[Error | Mailbox]:
    """Change a mailbox's address, keeping the mail in it.

     Changes the local part — `sales@example.com` becomes `hello@example.com` — with every message
    already in the mailbox intact.

    ⚖️ Part of the owner's 2026-08-16 ruling that a domain owner must be able to *"create the mailboxes
    easily and manage them in full"*.

    **A POST to a sub-resource rather than a field on `updateMailbox`, deliberately.** A rename moves
    where mail is delivered; a quota edit does not. Sharing a body would let a mistyped field change a
    customer's address as a side effect of resizing their mailbox, and would make the two
    indistinguishable in the audit log.

    ⛔ **The engine reads the mailbox back from the backend and refuses if the address did not actually
    change**, rather than trusting the backend's success response. It never falls back to create-then-
    delete: that would "work" on screen and silently destroy every stored message.

    `409` when the target address already exists on the domain; `422` for a mailbox that has not
    finished provisioning, and for the `system_managed` address the site sends from. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRename): The new local part for `renameMailbox`. Deliberately a body of its
            own rather than a field on `MailboxUpdate` — a rename moves where mail is delivered and a
            resize does not, and one body for both would make them indistinguishable in the audit log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Mailbox]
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
    body: MailboxRename,
) -> Error | Mailbox | None:
    """Change a mailbox's address, keeping the mail in it.

     Changes the local part — `sales@example.com` becomes `hello@example.com` — with every message
    already in the mailbox intact.

    ⚖️ Part of the owner's 2026-08-16 ruling that a domain owner must be able to *"create the mailboxes
    easily and manage them in full"*.

    **A POST to a sub-resource rather than a field on `updateMailbox`, deliberately.** A rename moves
    where mail is delivered; a quota edit does not. Sharing a body would let a mistyped field change a
    customer's address as a side effect of resizing their mailbox, and would make the two
    indistinguishable in the audit log.

    ⛔ **The engine reads the mailbox back from the backend and refuses if the address did not actually
    change**, rather than trusting the backend's success response. It never falls back to create-then-
    delete: that would "work" on screen and silently destroy every stored message.

    `409` when the target address already exists on the domain; `422` for a mailbox that has not
    finished provisioning, and for the `system_managed` address the site sends from. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxRename): The new local part for `renameMailbox`. Deliberately a body of its
            own rather than a field on `MailboxUpdate` — a rename moves where mail is delivered and a
            resize does not, and one body for both would make them indistinguishable in the audit log.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Mailbox
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
            body=body,
        )
    ).parsed
