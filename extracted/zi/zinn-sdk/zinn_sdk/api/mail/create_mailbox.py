from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox_create import MailboxCreate
from ...models.mailbox_created import MailboxCreated
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
    *,
    body: MailboxCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mail/services/{mail_service_id}/mailboxes".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailboxCreated | None:
    if response.status_code == 201:
        response_201 = MailboxCreated.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailboxCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxCreate,
) -> Response[Error | MailboxCreated]:
    """Create a mailbox.

     Creates `local@domain`. Send `password` to choose it (checked first; never echoed back), or omit it
    to get a generated one **returned once**. A password is never stored by us and cannot be read back —
    a lost one is replaced by `resetMailboxPassword`, not recovered. `password` is `null` when the
    backend reconciled to a mailbox that already existed and refused to rotate a live password; show
    that as "we could not display a password", never as a blank one.

    Requires `mail.manage`. Fails `409` on a duplicate address, and `422` when the service is not live
    yet or the domain is at its mailbox ceiling.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxCreated]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxCreate,
) -> Error | MailboxCreated | None:
    """Create a mailbox.

     Creates `local@domain`. Send `password` to choose it (checked first; never echoed back), or omit it
    to get a generated one **returned once**. A password is never stored by us and cannot be read back —
    a lost one is replaced by `resetMailboxPassword`, not recovered. `password` is `null` when the
    backend reconciled to a mailbox that already existed and refused to rotate a live password; show
    that as "we could not display a password", never as a blank one.

    Requires `mail.manage`. Fails `409` on a duplicate address, and `422` when the service is not live
    yet or the domain is at its mailbox ceiling.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxCreated
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxCreate,
) -> Response[Error | MailboxCreated]:
    """Create a mailbox.

     Creates `local@domain`. Send `password` to choose it (checked first; never echoed back), or omit it
    to get a generated one **returned once**. A password is never stored by us and cannot be read back —
    a lost one is replaced by `resetMailboxPassword`, not recovered. `password` is `null` when the
    backend reconciled to a mailbox that already existed and refused to rotate a live password; show
    that as "we could not display a password", never as a blank one.

    Requires `mail.manage`. Fails `409` on a duplicate address, and `422` when the service is not live
    yet or the domain is at its mailbox ceiling.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxCreated]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MailboxCreate,
) -> Error | MailboxCreated | None:
    """Create a mailbox.

     Creates `local@domain`. Send `password` to choose it (checked first; never echoed back), or omit it
    to get a generated one **returned once**. A password is never stored by us and cannot be read back —
    a lost one is replaced by `resetMailboxPassword`, not recovered. `password` is `null` when the
    backend reconciled to a mailbox that already existed and refused to rotate a live password; show
    that as "we could not display a password", never as a blank one.

    Requires `mail.manage`. Fails `409` on a duplicate address, and `422` when the service is not live
    yet or the domain is at its mailbox ceiling.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailboxCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxCreated
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
            body=body,
        )
    ).parsed
