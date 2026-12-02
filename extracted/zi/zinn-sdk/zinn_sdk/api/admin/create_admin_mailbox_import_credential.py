from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_import_credential_create import AdminImportCredentialCreate
from ...models.admin_import_credential_envelope import AdminImportCredentialEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
    *,
    body: AdminImportCredentialCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/mail/mailboxes/{mailbox_id}/import-credentials".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminImportCredentialEnvelope | Error | None:
    if response.status_code == 201:
        response_201 = AdminImportCredentialEnvelope.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminImportCredentialEnvelope | Error]:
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
    body: AdminImportCredentialCreate,
) -> Response[AdminImportCredentialEnvelope | Error]:
    """Mint an import credential for one mailbox and one move.

     Asks the mail server for an app password on THIS mailbox only, expiring at `expires_at` or 7 days
    from now, whichever is sooner; it keeps working when the customer changes their own password. The
    secret is written to the returned `vault_path` and is never in a response. Minting again for the
    same move revokes the previous one. Audited. Requires the staff key `platform.mail_relay.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminImportCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminImportCredentialEnvelope | Error]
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
    body: AdminImportCredentialCreate,
) -> AdminImportCredentialEnvelope | Error | None:
    """Mint an import credential for one mailbox and one move.

     Asks the mail server for an app password on THIS mailbox only, expiring at `expires_at` or 7 days
    from now, whichever is sooner; it keeps working when the customer changes their own password. The
    secret is written to the returned `vault_path` and is never in a response. Minting again for the
    same move revokes the previous one. Audited. Requires the staff key `platform.mail_relay.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminImportCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminImportCredentialEnvelope | Error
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
    body: AdminImportCredentialCreate,
) -> Response[AdminImportCredentialEnvelope | Error]:
    """Mint an import credential for one mailbox and one move.

     Asks the mail server for an app password on THIS mailbox only, expiring at `expires_at` or 7 days
    from now, whichever is sooner; it keeps working when the customer changes their own password. The
    secret is written to the returned `vault_path` and is never in a response. Minting again for the
    same move revokes the previous one. Audited. Requires the staff key `platform.mail_relay.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminImportCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminImportCredentialEnvelope | Error]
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
    body: AdminImportCredentialCreate,
) -> AdminImportCredentialEnvelope | Error | None:
    """Mint an import credential for one mailbox and one move.

     Asks the mail server for an app password on THIS mailbox only, expiring at `expires_at` or 7 days
    from now, whichever is sooner; it keeps working when the customer changes their own password. The
    secret is written to the returned `vault_path` and is never in a response. Minting again for the
    same move revokes the previous one. Audited. Requires the staff key `platform.mail_relay.manage`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminImportCredentialCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminImportCredentialEnvelope | Error
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
            body=body,
        )
    ).parsed
