from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mailbox_list import MailboxList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    mail_service_id: UUID,
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["q"] = q

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/services/{mail_service_id}/mailboxes".format(
            mail_service_id=quote(str(mail_service_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailboxList | None:
    if response.status_code == 200:
        response_200 = MailboxList.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | MailboxList]:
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
) -> Response[Error | MailboxList]:
    """List a domain's mailboxes.

     The mailboxes on this email service, cursor-paginated. Served from our own records rather than from
    the backend, so a listing never puts an external call in a hot path (CLAUDE.md §2.16). Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxList]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        cursor=cursor,
        limit=limit,
        q=q,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
) -> Error | MailboxList | None:
    """List a domain's mailboxes.

     The mailboxes on this email service, cursor-paginated. Served from our own records rather than from
    the backend, so a listing never puts an external call in a hot path (CLAUDE.md §2.16). Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxList
    """

    return sync_detailed(
        mail_service_id=mail_service_id,
        client=client,
        cursor=cursor,
        limit=limit,
        q=q,
    ).parsed


async def asyncio_detailed(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
) -> Response[Error | MailboxList]:
    """List a domain's mailboxes.

     The mailboxes on this email service, cursor-paginated. Served from our own records rather than from
    the backend, so a listing never puts an external call in a hot path (CLAUDE.md §2.16). Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailboxList]
    """

    kwargs = _get_kwargs(
        mail_service_id=mail_service_id,
        cursor=cursor,
        limit=limit,
        q=q,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    mail_service_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
) -> Error | MailboxList | None:
    """List a domain's mailboxes.

     The mailboxes on this email service, cursor-paginated. Served from our own records rather than from
    the backend, so a listing never puts an external call in a hot path (CLAUDE.md §2.16). Requires
    `mail.view`.

    Args:
        mail_service_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailboxList
    """

    return (
        await asyncio_detailed(
            mail_service_id=mail_service_id,
            client=client,
            cursor=cursor,
            limit=limit,
            q=q,
        )
    ).parsed
