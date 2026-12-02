from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    mailbox_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/mailboxes/{mailbox_id}/apple-profile".format(
            mailbox_id=quote(str(mailbox_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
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
) -> Response[Error]:
    """An Apple configuration profile for this mailbox.

     A `.mobileconfig` that sets the mailbox up on iOS or macOS in one tap. It carries the hostnames,
    ports and username; **no password is in it** — the person types their own when the profile installs,
    so the file is safe to download, e-mail to yourself or keep. `404` when the mailbox is on Google
    Workspace or Microsoft 365, whose own profiles configure calendars and contacts as well and are the
    better answer. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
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
) -> Error | None:
    """An Apple configuration profile for this mailbox.

     A `.mobileconfig` that sets the mailbox up on iOS or macOS in one tap. It carries the hostnames,
    ports and username; **no password is in it** — the person types their own when the profile installs,
    so the file is safe to download, e-mail to yourself or keep. `404` when the mailbox is on Google
    Workspace or Microsoft 365, whose own profiles configure calendars and contacts as well and are the
    better answer. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        mailbox_id=mailbox_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    mailbox_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error]:
    """An Apple configuration profile for this mailbox.

     A `.mobileconfig` that sets the mailbox up on iOS or macOS in one tap. It carries the hostnames,
    ports and username; **no password is in it** — the person types their own when the profile installs,
    so the file is safe to download, e-mail to yourself or keep. `404` when the mailbox is on Google
    Workspace or Microsoft 365, whose own profiles configure calendars and contacts as well and are the
    better answer. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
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
) -> Error | None:
    """An Apple configuration profile for this mailbox.

     A `.mobileconfig` that sets the mailbox up on iOS or macOS in one tap. It carries the hostnames,
    ports and username; **no password is in it** — the person types their own when the profile installs,
    so the file is safe to download, e-mail to yourself or keep. `404` when the mailbox is on Google
    Workspace or Microsoft 365, whose own profiles configure calendars and contacts as well and are the
    better answer. Requires `mail.view`.

    Args:
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            mailbox_id=mailbox_id,
            client=client,
        )
    ).parsed
