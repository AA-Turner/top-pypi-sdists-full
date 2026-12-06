from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_spam_settings import MailSpamSettings
from ...types import Response


def _get_kwargs(
    mail_service_id: UUID,
    *,
    body: MailSpamSettings,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/mail/services/{mail_service_id}/spam-settings".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailSpamSettings | None:
    if response.status_code == 200:
        response_200 = MailSpamSettings.from_dict(response.json())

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
) -> Response[Error | MailSpamSettings]:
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
    body: MailSpamSettings,
) -> Response[Error | MailSpamSettings]:
    """Save the domain's spam settings.

     Replaces both lists and the junk policy, and applies them to every mailbox on the domain (a mailbox
    created later inherits them). A blocked sender's mail goes to the Junk folder and is never forwarded
    or auto-replied to; an allowed sender's mail goes to the inbox even when its spam score says Junk,
    unless the sender's domain publishes a reject or quarantine DMARC policy and the message failed it,
    or the message passed none of SPF, DKIM and DMARC (a forged allowed sender stays in Junk); `junk:
    false` keeps all mail in the inbox. A message addressed to mailboxes on more than one domain is
    judged by the spam score alone. Entries are addresses (`friend@example.com`) or whole domains
    (`example.com`), at most 500 per list, and a sender cannot be in both lists. The settings are stored
    only after the mail server took them. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailSpamSettings): A domain's spam settings (P4-073).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailSpamSettings]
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
    body: MailSpamSettings,
) -> Error | MailSpamSettings | None:
    """Save the domain's spam settings.

     Replaces both lists and the junk policy, and applies them to every mailbox on the domain (a mailbox
    created later inherits them). A blocked sender's mail goes to the Junk folder and is never forwarded
    or auto-replied to; an allowed sender's mail goes to the inbox even when its spam score says Junk,
    unless the sender's domain publishes a reject or quarantine DMARC policy and the message failed it,
    or the message passed none of SPF, DKIM and DMARC (a forged allowed sender stays in Junk); `junk:
    false` keeps all mail in the inbox. A message addressed to mailboxes on more than one domain is
    judged by the spam score alone. Entries are addresses (`friend@example.com`) or whole domains
    (`example.com`), at most 500 per list, and a sender cannot be in both lists. The settings are stored
    only after the mail server took them. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailSpamSettings): A domain's spam settings (P4-073).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailSpamSettings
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
    body: MailSpamSettings,
) -> Response[Error | MailSpamSettings]:
    """Save the domain's spam settings.

     Replaces both lists and the junk policy, and applies them to every mailbox on the domain (a mailbox
    created later inherits them). A blocked sender's mail goes to the Junk folder and is never forwarded
    or auto-replied to; an allowed sender's mail goes to the inbox even when its spam score says Junk,
    unless the sender's domain publishes a reject or quarantine DMARC policy and the message failed it,
    or the message passed none of SPF, DKIM and DMARC (a forged allowed sender stays in Junk); `junk:
    false` keeps all mail in the inbox. A message addressed to mailboxes on more than one domain is
    judged by the spam score alone. Entries are addresses (`friend@example.com`) or whole domains
    (`example.com`), at most 500 per list, and a sender cannot be in both lists. The settings are stored
    only after the mail server took them. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailSpamSettings): A domain's spam settings (P4-073).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailSpamSettings]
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
    body: MailSpamSettings,
) -> Error | MailSpamSettings | None:
    """Save the domain's spam settings.

     Replaces both lists and the junk policy, and applies them to every mailbox on the domain (a mailbox
    created later inherits them). A blocked sender's mail goes to the Junk folder and is never forwarded
    or auto-replied to; an allowed sender's mail goes to the inbox even when its spam score says Junk,
    unless the sender's domain publishes a reject or quarantine DMARC policy and the message failed it,
    or the message passed none of SPF, DKIM and DMARC (a forged allowed sender stays in Junk); `junk:
    false` keeps all mail in the inbox. A message addressed to mailboxes on more than one domain is
    judged by the spam score alone. Entries are addresses (`friend@example.com`) or whole domains
    (`example.com`), at most 500 per list, and a sender cannot be in both lists. The settings are stored
    only after the mail server took them. Requires `mail.manage`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MailSpamSettings): A domain's spam settings (P4-073).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailSpamSettings
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
            body=body,
        )
    ).parsed
