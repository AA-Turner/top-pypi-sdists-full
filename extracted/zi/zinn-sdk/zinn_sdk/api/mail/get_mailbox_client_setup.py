from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox_client_setup import MailboxClientSetup
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/mailboxes/{mailbox_id}/client-setup".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailboxClientSetup | None:
    if response.status_code == 200:
        response_200 = MailboxClientSetup.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailboxClientSetup]:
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
) -> Response[Error | MailboxClientSetup]:
    """Everything needed to add this mailbox to a mail app.

     The hostnames, ports, socket security and username for **this mailbox**, so a customer can set it up
    on a phone, in Outlook, in Apple Mail or in Thunderbird without asking us. One payload for every
    client — the per-client wording is translated copy on the surfaces that render it, not part of this
    contract.

    The `username` is the **full address** on both servers, stated rather than left to be derived: it is
    the single most common thing a person types wrongly. `apple_profile_available` and
    `autodiscover_available` say whether the two self-configuring routes exist for this mailbox — they
    do for Zinn®'s own email, and not for Google Workspace or Microsoft 365, whose own clients already
    know their provider. A `zinn` service under a white-label account is a `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxClientSetup]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailboxClientSetup | None:
    """Everything needed to add this mailbox to a mail app.

     The hostnames, ports, socket security and username for **this mailbox**, so a customer can set it up
    on a phone, in Outlook, in Apple Mail or in Thunderbird without asking us. One payload for every
    client — the per-client wording is translated copy on the surfaces that render it, not part of this
    contract.

    The `username` is the **full address** on both servers, stated rather than left to be derived: it is
    the single most common thing a person types wrongly. `apple_profile_available` and
    `autodiscover_available` say whether the two self-configuring routes exist for this mailbox — they
    do for Zinn®'s own email, and not for Google Workspace or Microsoft 365, whose own clients already
    know their provider. A `zinn` service under a white-label account is a `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxClientSetup
    """

    return sync_detailed(
        mailbox_id=mailbox_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailboxClientSetup]:
    """Everything needed to add this mailbox to a mail app.

     The hostnames, ports, socket security and username for **this mailbox**, so a customer can set it up
    on a phone, in Outlook, in Apple Mail or in Thunderbird without asking us. One payload for every
    client — the per-client wording is translated copy on the surfaces that render it, not part of this
    contract.

    The `username` is the **full address** on both servers, stated rather than left to be derived: it is
    the single most common thing a person types wrongly. `apple_profile_available` and
    `autodiscover_available` say whether the two self-configuring routes exist for this mailbox — they
    do for Zinn®'s own email, and not for Google Workspace or Microsoft 365, whose own clients already
    know their provider. A `zinn` service under a white-label account is a `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxClientSetup]
    """

    kwargs = _get_kwargs(
        mailbox_id=mailbox_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MailboxClientSetup | None:
    """Everything needed to add this mailbox to a mail app.

     The hostnames, ports, socket security and username for **this mailbox**, so a customer can set it up
    on a phone, in Outlook, in Apple Mail or in Thunderbird without asking us. One payload for every
    client — the per-client wording is translated copy on the surfaces that render it, not part of this
    contract.

    The `username` is the **full address** on both servers, stated rather than left to be derived: it is
    the single most common thing a person types wrongly. `apple_profile_available` and
    `autodiscover_available` say whether the two self-configuring routes exist for this mailbox — they
    do for Zinn®'s own email, and not for Google Workspace or Microsoft 365, whose own clients already
    know their provider. A `zinn` service under a white-label account is a `422`: our hostnames must not
    reach a reseller's client (W40-MAIL). Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxClientSetup
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
        )
    ).parsed
