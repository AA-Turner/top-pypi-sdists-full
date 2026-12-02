from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_responder import MailResponder
from ...models.mail_responder_update import MailResponderUpdate
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
    responder_id: str,
    *,
    body: MailResponderUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/mail/services/{mail_service_id}/responders/{responder_id}".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
            responder_id=quote(str(responder_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailResponder | None:
    if response.status_code == 200:
        response_200 = MailResponder.from_dict(response.json())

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
) -> Response[Error | MailResponder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mail_service_id: UUID,
    responder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailResponderUpdate,
) -> Response[Error | MailResponder]:
    """Edit an auto-reply.

     Changes the message and its schedule. **The address is not part of this body** — an auto-reply
    belongs to a mailbox, and the address is *which mailbox you are editing* rather than a property of
    the reply.

    ⭐ This used to say *"the mail backend has no rename verb"*. That was **false** and was the stated
    premise of a decision to offer no rename at all; measured against the live upstream hosting API on
    2026-08-16, a mailbox renames **in place**, same id, contents intact. Use `renameMailbox` to change
    an address, or a forwarder to give a mailbox a second one.

    The responder is returned **as the backend reports it back after the write**, not as it was sent:
    the mail backend answers an applied update and an ignored one with the same empty body, so echoing
    the request would be a fabricated success (D9256). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        responder_id (str):
        body (MailResponderUpdate): ⛔ **No `local` on this body** — an auto-reply belongs to a
            mailbox, so the address is which mailbox you are editing, not a field of the reply.

            ⭐ It previously read *"the mail backend has no rename verb"*, which was false. Change an
            address with `renameMailbox`; add a forwarder to give a mailbox a second one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailResponder]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        responder_id=responder_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    responder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailResponderUpdate,
) -> Error | MailResponder | None:
    """Edit an auto-reply.

     Changes the message and its schedule. **The address is not part of this body** — an auto-reply
    belongs to a mailbox, and the address is *which mailbox you are editing* rather than a property of
    the reply.

    ⭐ This used to say *"the mail backend has no rename verb"*. That was **false** and was the stated
    premise of a decision to offer no rename at all; measured against the live upstream hosting API on
    2026-08-16, a mailbox renames **in place**, same id, contents intact. Use `renameMailbox` to change
    an address, or a forwarder to give a mailbox a second one.

    The responder is returned **as the backend reports it back after the write**, not as it was sent:
    the mail backend answers an applied update and an ignored one with the same empty body, so echoing
    the request would be a fabricated success (D9256). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        responder_id (str):
        body (MailResponderUpdate): ⛔ **No `local` on this body** — an auto-reply belongs to a
            mailbox, so the address is which mailbox you are editing, not a field of the reply.

            ⭐ It previously read *"the mail backend has no rename verb"*, which was false. Change an
            address with `renameMailbox`; add a forwarder to give a mailbox a second one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailResponder
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        responder_id=responder_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    responder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailResponderUpdate,
) -> Response[Error | MailResponder]:
    """Edit an auto-reply.

     Changes the message and its schedule. **The address is not part of this body** — an auto-reply
    belongs to a mailbox, and the address is *which mailbox you are editing* rather than a property of
    the reply.

    ⭐ This used to say *"the mail backend has no rename verb"*. That was **false** and was the stated
    premise of a decision to offer no rename at all; measured against the live upstream hosting API on
    2026-08-16, a mailbox renames **in place**, same id, contents intact. Use `renameMailbox` to change
    an address, or a forwarder to give a mailbox a second one.

    The responder is returned **as the backend reports it back after the write**, not as it was sent:
    the mail backend answers an applied update and an ignored one with the same empty body, so echoing
    the request would be a fabricated success (D9256). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        responder_id (str):
        body (MailResponderUpdate): ⛔ **No `local` on this body** — an auto-reply belongs to a
            mailbox, so the address is which mailbox you are editing, not a field of the reply.

            ⭐ It previously read *"the mail backend has no rename verb"*, which was false. Change an
            address with `renameMailbox`; add a forwarder to give a mailbox a second one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailResponder]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        responder_id=responder_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    responder_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MailResponderUpdate,
) -> Error | MailResponder | None:
    """Edit an auto-reply.

     Changes the message and its schedule. **The address is not part of this body** — an auto-reply
    belongs to a mailbox, and the address is *which mailbox you are editing* rather than a property of
    the reply.

    ⭐ This used to say *"the mail backend has no rename verb"*. That was **false** and was the stated
    premise of a decision to offer no rename at all; measured against the live upstream hosting API on
    2026-08-16, a mailbox renames **in place**, same id, contents intact. Use `renameMailbox` to change
    an address, or a forwarder to give a mailbox a second one.

    The responder is returned **as the backend reports it back after the write**, not as it was sent:
    the mail backend answers an applied update and an ignored one with the same empty body, so echoing
    the request would be a fabricated success (D9256). Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        responder_id (str):
        body (MailResponderUpdate): ⛔ **No `local` on this body** — an auto-reply belongs to a
            mailbox, so the address is which mailbox you are editing, not a field of the reply.

            ⭐ It previously read *"the mail backend has no rename verb"*, which was false. Change an
            address with `renameMailbox`; add a forwarder to give a mailbox a second one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailResponder
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            responder_id=responder_id,
            client=client,
            body=body,
        )
    ).parsed
