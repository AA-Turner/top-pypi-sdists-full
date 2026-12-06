from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox_restore_point_list import MailboxRestorePointList
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/mailboxes/{mailbox_id}/restore-points".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MailboxRestorePointList | None:
    if response.status_code == 200:
        response_200 = MailboxRestorePointList.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailboxRestorePointList]:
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
) -> Response[Error | MailboxRestorePointList]:
    """List the backups this mailbox can be restored from.

     The backups of the mail store that hold this mailbox, newest first: the hourly copies of the last
    `schedule.recent_kept_hours` hours and the nightly exports of the last `schedule.nightly_kept_days`
    days. Never one older than the mailbox itself, and never one past its backup lifecycle. `schedule`
    states the real cadence and retention, for copy that must not type its own. Each names the folder a
    restore from it is written under (`Restored <date> UTC`). Read with a read-only backup credential.
    `503` when the backups cannot be reached. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxRestorePointList]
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
) -> Error | MailboxRestorePointList | None:
    """List the backups this mailbox can be restored from.

     The backups of the mail store that hold this mailbox, newest first: the hourly copies of the last
    `schedule.recent_kept_hours` hours and the nightly exports of the last `schedule.nightly_kept_days`
    days. Never one older than the mailbox itself, and never one past its backup lifecycle. `schedule`
    states the real cadence and retention, for copy that must not type its own. Each names the folder a
    restore from it is written under (`Restored <date> UTC`). Read with a read-only backup credential.
    `503` when the backups cannot be reached. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxRestorePointList
    """

    return sync_detailed(
        mailbox_id=mailbox_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MailboxRestorePointList]:
    """List the backups this mailbox can be restored from.

     The backups of the mail store that hold this mailbox, newest first: the hourly copies of the last
    `schedule.recent_kept_hours` hours and the nightly exports of the last `schedule.nightly_kept_days`
    days. Never one older than the mailbox itself, and never one past its backup lifecycle. `schedule`
    states the real cadence and retention, for copy that must not type its own. Each names the folder a
    restore from it is written under (`Restored <date> UTC`). Read with a read-only backup credential.
    `503` when the backups cannot be reached. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxRestorePointList]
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
) -> Error | MailboxRestorePointList | None:
    """List the backups this mailbox can be restored from.

     The backups of the mail store that hold this mailbox, newest first: the hourly copies of the last
    `schedule.recent_kept_hours` hours and the nightly exports of the last `schedule.nightly_kept_days`
    days. Never one older than the mailbox itself, and never one past its backup lifecycle. `schedule`
    states the real cadence and retention, for copy that must not type its own. Each names the folder a
    restore from it is written under (`Restored <date> UTC`). Read with a read-only backup credential.
    `503` when the backups cannot be reached. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxRestorePointList
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
        )
    ).parsed
