from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_cold_reply import EmailMarketingColdReply
from ...models.email_marketing_cold_reply_answer import EmailMarketingColdReplyAnswer
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    reply_id: UUID,
    *,
    body: EmailMarketingColdReplyAnswer,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/email-marketing/cold/replies/{reply_id}/answer".format(
            reply_id=quote(str(reply_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmailMarketingColdReply | Error | None:
    if response.status_code == 202:
        response_202 = EmailMarketingColdReply.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[EmailMarketingColdReply | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdReplyAnswer,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdReply | Error]:
    """Answer a Unibox reply, in-thread, from the mailbox it reached.

     Gated on `email_marketing.manage`. Queues one plain-text answer to a reply from a person and starts
    its send on the Cold Outreach worker: it goes from the same mailbox, through that mailbox's own mail
    server, with `In-Reply-To` and `References` set so it files in the same conversation. One answer per
    reply: `409` while one is queued or once it was sent; a `failed` answer may be sent again. A bounce,
    automatic reply or unsubscribe request is refused with `400` (field `kind`); an empty or over-long
    body with `400` (field `body`). `503` when the send could not be started (nothing was sent; the
    reply is left `failed` so it can be retried). `404` outside the caller's organisation.

    Args:
        reply_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdReplyAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdReply | Error]
    """

    kwargs = _get_kwargs(
        reply_id=reply_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdReplyAnswer,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdReply | Error | None:
    """Answer a Unibox reply, in-thread, from the mailbox it reached.

     Gated on `email_marketing.manage`. Queues one plain-text answer to a reply from a person and starts
    its send on the Cold Outreach worker: it goes from the same mailbox, through that mailbox's own mail
    server, with `In-Reply-To` and `References` set so it files in the same conversation. One answer per
    reply: `409` while one is queued or once it was sent; a `failed` answer may be sent again. A bounce,
    automatic reply or unsubscribe request is refused with `400` (field `kind`); an empty or over-long
    body with `400` (field `body`). `503` when the send could not be started (nothing was sent; the
    reply is left `failed` so it can be retried). `404` outside the caller's organisation.

    Args:
        reply_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdReplyAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdReply | Error
    """

    return sync_detailed(
        reply_id=reply_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdReplyAnswer,
    org_id: UUID | Unset = UNSET,
) -> Response[EmailMarketingColdReply | Error]:
    """Answer a Unibox reply, in-thread, from the mailbox it reached.

     Gated on `email_marketing.manage`. Queues one plain-text answer to a reply from a person and starts
    its send on the Cold Outreach worker: it goes from the same mailbox, through that mailbox's own mail
    server, with `In-Reply-To` and `References` set so it files in the same conversation. One answer per
    reply: `409` while one is queued or once it was sent; a `failed` answer may be sent again. A bounce,
    automatic reply or unsubscribe request is refused with `400` (field `kind`); an empty or over-long
    body with `400` (field `body`). `503` when the send could not be started (nothing was sent; the
    reply is left `failed` so it can be retried). `404` outside the caller's organisation.

    Args:
        reply_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdReplyAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmailMarketingColdReply | Error]
    """

    kwargs = _get_kwargs(
        reply_id=reply_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingColdReplyAnswer,
    org_id: UUID | Unset = UNSET,
) -> EmailMarketingColdReply | Error | None:
    """Answer a Unibox reply, in-thread, from the mailbox it reached.

     Gated on `email_marketing.manage`. Queues one plain-text answer to a reply from a person and starts
    its send on the Cold Outreach worker: it goes from the same mailbox, through that mailbox's own mail
    server, with `In-Reply-To` and `References` set so it files in the same conversation. One answer per
    reply: `409` while one is queued or once it was sent; a `failed` answer may be sent again. A bounce,
    automatic reply or unsubscribe request is refused with `400` (field `kind`); an empty or over-long
    body with `400` (field `body`). `503` when the send could not be started (nothing was sent; the
    reply is left `failed` so it can be retried). `404` outside the caller's organisation.

    Args:
        reply_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingColdReplyAnswer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmailMarketingColdReply | Error
    """

    return (
        await asyncio_detailed(
            reply_id=reply_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
