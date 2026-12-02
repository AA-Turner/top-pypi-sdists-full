from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox_import import MailboxImport
from ...models.mailbox_import_create import MailboxImportCreate
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
    *,
    body: MailboxImportCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/mailboxes/{mailbox_id}/imports".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailboxImport | None:
    if response.status_code == 201:
        response_201 = MailboxImport.from_dict(response.json())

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
) -> Response[Error | MailboxImport]:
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
    body: MailboxImportCreate,
) -> Response[Error | MailboxImport]:
    """Import mail from another provider into this mailbox.

     Copies every folder of a mailbox at another provider (over IMAP, read-only at the source) into this
    mailbox, then keeps re-syncing new mail every 6 hours (or on request) until it is finished,
    cancelled, or 14 days have passed. Messages already in a folder are never copied twice. The outside
    password goes straight to our secret store, is never stored anywhere else or returned, and is
    deleted when the import ends. Only mailboxes on our own mail service, one open import per mailbox
    (`409`). A host that is, or resolves to, an internal address is refused (`422`), and only the IMAP
    ports `993` and `143` are accepted (`0` tries both). A refused outside password shows as a failed
    import with `error_code: source_login_refused`. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxImportCreate): Body for `startMailboxImport`: how to sign in to the mailbox
            at the other provider. `password` is write-only and is never returned or stored outside
            our secret store.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxImport]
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
    body: MailboxImportCreate,
) -> Error | MailboxImport | None:
    """Import mail from another provider into this mailbox.

     Copies every folder of a mailbox at another provider (over IMAP, read-only at the source) into this
    mailbox, then keeps re-syncing new mail every 6 hours (or on request) until it is finished,
    cancelled, or 14 days have passed. Messages already in a folder are never copied twice. The outside
    password goes straight to our secret store, is never stored anywhere else or returned, and is
    deleted when the import ends. Only mailboxes on our own mail service, one open import per mailbox
    (`409`). A host that is, or resolves to, an internal address is refused (`422`), and only the IMAP
    ports `993` and `143` are accepted (`0` tries both). A refused outside password shows as a failed
    import with `error_code: source_login_refused`. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxImportCreate): Body for `startMailboxImport`: how to sign in to the mailbox
            at the other provider. `password` is write-only and is never returned or stored outside
            our secret store.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxImport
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
    body: MailboxImportCreate,
) -> Response[Error | MailboxImport]:
    """Import mail from another provider into this mailbox.

     Copies every folder of a mailbox at another provider (over IMAP, read-only at the source) into this
    mailbox, then keeps re-syncing new mail every 6 hours (or on request) until it is finished,
    cancelled, or 14 days have passed. Messages already in a folder are never copied twice. The outside
    password goes straight to our secret store, is never stored anywhere else or returned, and is
    deleted when the import ends. Only mailboxes on our own mail service, one open import per mailbox
    (`409`). A host that is, or resolves to, an internal address is refused (`422`), and only the IMAP
    ports `993` and `143` are accepted (`0` tries both). A refused outside password shows as a failed
    import with `error_code: source_login_refused`. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxImportCreate): Body for `startMailboxImport`: how to sign in to the mailbox
            at the other provider. `password` is write-only and is never returned or stored outside
            our secret store.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxImport]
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
    body: MailboxImportCreate,
) -> Error | MailboxImport | None:
    """Import mail from another provider into this mailbox.

     Copies every folder of a mailbox at another provider (over IMAP, read-only at the source) into this
    mailbox, then keeps re-syncing new mail every 6 hours (or on request) until it is finished,
    cancelled, or 14 days have passed. Messages already in a folder are never copied twice. The outside
    password goes straight to our secret store, is never stored anywhere else or returned, and is
    deleted when the import ends. Only mailboxes on our own mail service, one open import per mailbox
    (`409`). A host that is, or resolves to, an internal address is refused (`422`), and only the IMAP
    ports `993` and `143` are accepted (`0` tries both). A refused outside password shows as a failed
    import with `error_code: source_login_refused`. Audited. Requires `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxImportCreate): Body for `startMailboxImport`: how to sign in to the mailbox
            at the other provider. `password` is write-only and is never returned or stored outside
            our secret store.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxImport
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
            body=body,
        )
    ).parsed
