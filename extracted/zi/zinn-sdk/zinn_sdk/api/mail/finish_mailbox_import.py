from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox_import import MailboxImport
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
    import_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/mailboxes/{mailbox_id}/imports/{import_id}/finish".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
            import_id=quote(str(import_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailboxImport | None:
    if response.status_code == 200:
        response_200 = MailboxImport.from_dict(response.json())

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
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailboxImport]:
    """Finish an import (you have switched to us).

     Ends an open import: no more re-syncs, the temporary access to this mailbox is revoked and the
    outside password is deleted from our secret store. The copied mail stays. Audited. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxImport]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
        import_id=import_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mailbox_id: UUID,
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailboxImport | None:
    """Finish an import (you have switched to us).

     Ends an open import: no more re-syncs, the temporary access to this mailbox is revoked and the
    outside password is deleted from our secret store. The copied mail stays. Audited. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxImport
    """

    return sync_detailed(
        mailbox_id=mailbox_id,
        import_id=import_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mailbox_id: UUID,
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailboxImport]:
    """Finish an import (you have switched to us).

     Ends an open import: no more re-syncs, the temporary access to this mailbox is revoked and the
    outside password is deleted from our secret store. The copied mail stays. Audited. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxImport]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
        import_id=import_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mailbox_id: UUID,
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailboxImport | None:
    """Finish an import (you have switched to us).

     Ends an open import: no more re-syncs, the temporary access to this mailbox is revoked and the
    outside password is deleted from our secret store. The copied mail stays. Audited. Requires
    `mail.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        import_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxImport
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            import_id=import_id,
            client=client,
        )
    ).parsed
