from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_reply_list import EmailMarketingColdReplyList
from ...models.error import Error
from ...models.list_email_marketing_cold_replies_kind import ListEmailMarketingColdRepliesKind
from ...models.list_email_marketing_cold_replies_unread import ListEmailMarketingColdRepliesUnread
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    kind: ListEmailMarketingColdRepliesKind | Unset = UNSET,
    unread: ListEmailMarketingColdRepliesUnread | Unset = UNSET,
    from_email: str | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
    sequence_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_kind: str | Unset = UNSET
    if not isinstance(kind, Unset):
        json_kind = kind.value

    params["kind"] = json_kind

    json_unread: str | Unset = UNSET
    if not isinstance(unread, Unset):
        json_unread = unread.value

    params["unread"] = json_unread

    params["from_email"] = from_email

    json_mailbox_id: str | Unset = UNSET
    if not isinstance(mailbox_id, Unset):
        json_mailbox_id = str(mailbox_id)
    params["mailbox_id"] = json_mailbox_id

    json_sequence_id: str | Unset = UNSET
    if not isinstance(sequence_id, Unset):
        json_sequence_id = str(sequence_id)
    params["sequence_id"] = json_sequence_id

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/email-marketing/cold/replies",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdReplyList | Error | None:
    if response.status_code == 200:
        response_200 = EmailMarketingColdReplyList.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[EmailMarketingColdReplyList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    kind: ListEmailMarketingColdRepliesKind | Unset = UNSET,
    unread: ListEmailMarketingColdRepliesUnread | Unset = UNSET,
    from_email: str | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
    sequence_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[EmailMarketingColdReplyList | Error]:
    """The Unibox - every reply, automatic reply, bounce and unsubscribe to a cold thread.

     Gated on `email_marketing.view`. Newest first, 50 a page; pass `next_cursor` back as `cursor` for
    the next page. Only mail that answers a message we sent from one of the organisation's mailboxes is
    stored; everything else in the inbox is never read past its headers. `unread` counts unread real
    replies. A bad filter is refused with `400` naming the field. Rows are kept 13 months.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListEmailMarketingColdRepliesKind | Unset):
        unread (ListEmailMarketingColdRepliesUnread | Unset):
        from_email (str | Unset):
        mailbox_id (UUID | Unset):
        sequence_id (UUID | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdReplyList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        kind=kind,
        unread=unread,
        from_email=from_email,
        mailbox_id=mailbox_id,
        sequence_id=sequence_id,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    kind: ListEmailMarketingColdRepliesKind | Unset = UNSET,
    unread: ListEmailMarketingColdRepliesUnread | Unset = UNSET,
    from_email: str | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
    sequence_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> EmailMarketingColdReplyList | Error | None:
    """The Unibox - every reply, automatic reply, bounce and unsubscribe to a cold thread.

     Gated on `email_marketing.view`. Newest first, 50 a page; pass `next_cursor` back as `cursor` for
    the next page. Only mail that answers a message we sent from one of the organisation's mailboxes is
    stored; everything else in the inbox is never read past its headers. `unread` counts unread real
    replies. A bad filter is refused with `400` naming the field. Rows are kept 13 months.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListEmailMarketingColdRepliesKind | Unset):
        unread (ListEmailMarketingColdRepliesUnread | Unset):
        from_email (str | Unset):
        mailbox_id (UUID | Unset):
        sequence_id (UUID | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdReplyList | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        kind=kind,
        unread=unread,
        from_email=from_email,
        mailbox_id=mailbox_id,
        sequence_id=sequence_id,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    kind: ListEmailMarketingColdRepliesKind | Unset = UNSET,
    unread: ListEmailMarketingColdRepliesUnread | Unset = UNSET,
    from_email: str | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
    sequence_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> Response[EmailMarketingColdReplyList | Error]:
    """The Unibox - every reply, automatic reply, bounce and unsubscribe to a cold thread.

     Gated on `email_marketing.view`. Newest first, 50 a page; pass `next_cursor` back as `cursor` for
    the next page. Only mail that answers a message we sent from one of the organisation's mailboxes is
    stored; everything else in the inbox is never read past its headers. `unread` counts unread real
    replies. A bad filter is refused with `400` naming the field. Rows are kept 13 months.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListEmailMarketingColdRepliesKind | Unset):
        unread (ListEmailMarketingColdRepliesUnread | Unset):
        from_email (str | Unset):
        mailbox_id (UUID | Unset):
        sequence_id (UUID | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdReplyList | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        kind=kind,
        unread=unread,
        from_email=from_email,
        mailbox_id=mailbox_id,
        sequence_id=sequence_id,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    kind: ListEmailMarketingColdRepliesKind | Unset = UNSET,
    unread: ListEmailMarketingColdRepliesUnread | Unset = UNSET,
    from_email: str | Unset = UNSET,
    mailbox_id: UUID | Unset = UNSET,
    sequence_id: UUID | Unset = UNSET,
    cursor: str | Unset = UNSET,
) -> EmailMarketingColdReplyList | Error | None:
    """The Unibox - every reply, automatic reply, bounce and unsubscribe to a cold thread.

     Gated on `email_marketing.view`. Newest first, 50 a page; pass `next_cursor` back as `cursor` for
    the next page. Only mail that answers a message we sent from one of the organisation's mailboxes is
    stored; everything else in the inbox is never read past its headers. `unread` counts unread real
    replies. A bad filter is refused with `400` naming the field. Rows are kept 13 months.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (ListEmailMarketingColdRepliesKind | Unset):
        unread (ListEmailMarketingColdRepliesUnread | Unset):
        from_email (str | Unset):
        mailbox_id (UUID | Unset):
        sequence_id (UUID | Unset):
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdReplyList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            kind=kind,
            unread=unread,
            from_email=from_email,
            mailbox_id=mailbox_id,
            sequence_id=sequence_id,
            cursor=cursor,
        )
    ).parsed
