from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_chat_ticket_create import PublicChatTicketCreate
from ...models.public_chat_ticket_created import PublicChatTicketCreated
from ...types import UNSET, Response, Unset


def _get_kwargs(
    public_key: str,
    conversation_id: UUID,
    *,
    body: PublicChatTicketCreate,
    after: int | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["after"] = after

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/chat/{public_key}/conversations/{conversation_id}/ticket".format(
            public_key=quote(str(public_key), safe=""),
            conversation_id=quote(str(conversation_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | PublicChatTicketCreated | None:
    if response.status_code == 201:
        response_201 = PublicChatTicketCreated.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = cast(Any, None)
        return response_202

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
) -> Response[Any | Error | PublicChatTicketCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatTicketCreate,
    after: int | Unset = UNSET,
) -> Response[Any | Error | PublicChatTicketCreated]:
    """The visitor turns the chat into a support ticket (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Only OUR OWN chat widget (owned by the platform
    org) has this route; every customer's widget answers `404`, like an unknown key. Files a real
    support ticket in the plugin-support desk with the chat transcript attached, e-mails the visitor a
    copy, and the AI ticket agent answers it.

    Four controls in order, so the vendor call is last: a fail-closed budget per client and globally
    (`429`), the visitor token, a honeypot field (`website`, answered `202` and discarded), and
    Cloudflare Turnstile verified server-side and fail-closed (`422`).

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):
        body (PublicChatTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicChatTicketCreated]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        conversation_id=conversation_id,
        body=body,
        after=after,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatTicketCreate,
    after: int | Unset = UNSET,
) -> Any | Error | PublicChatTicketCreated | None:
    """The visitor turns the chat into a support ticket (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Only OUR OWN chat widget (owned by the platform
    org) has this route; every customer's widget answers `404`, like an unknown key. Files a real
    support ticket in the plugin-support desk with the chat transcript attached, e-mails the visitor a
    copy, and the AI ticket agent answers it.

    Four controls in order, so the vendor call is last: a fail-closed budget per client and globally
    (`429`), the visitor token, a honeypot field (`website`, answered `202` and discarded), and
    Cloudflare Turnstile verified server-side and fail-closed (`422`).

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):
        body (PublicChatTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicChatTicketCreated
    """

    return sync_detailed(
        public_key=public_key,
        conversation_id=conversation_id,
        client=client,
        body=body,
        after=after,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatTicketCreate,
    after: int | Unset = UNSET,
) -> Response[Any | Error | PublicChatTicketCreated]:
    """The visitor turns the chat into a support ticket (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Only OUR OWN chat widget (owned by the platform
    org) has this route; every customer's widget answers `404`, like an unknown key. Files a real
    support ticket in the plugin-support desk with the chat transcript attached, e-mails the visitor a
    copy, and the AI ticket agent answers it.

    Four controls in order, so the vendor call is last: a fail-closed budget per client and globally
    (`429`), the visitor token, a honeypot field (`website`, answered `202` and discarded), and
    Cloudflare Turnstile verified server-side and fail-closed (`422`).

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):
        body (PublicChatTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicChatTicketCreated]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        conversation_id=conversation_id,
        body=body,
        after=after,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatTicketCreate,
    after: int | Unset = UNSET,
) -> Any | Error | PublicChatTicketCreated | None:
    """The visitor turns the chat into a support ticket (our own websites only).

     **Anonymous**, authorised by `X-Zinn-Chat-Token`. Only OUR OWN chat widget (owned by the platform
    org) has this route; every customer's widget answers `404`, like an unknown key. Files a real
    support ticket in the plugin-support desk with the chat transcript attached, e-mails the visitor a
    copy, and the AI ticket agent answers it.

    Four controls in order, so the vendor call is last: a fail-closed budget per client and globally
    (`429`), the visitor token, a honeypot field (`website`, answered `202` and discarded), and
    Cloudflare Turnstile verified server-side and fail-closed (`422`).

    Args:
        public_key (str):
        conversation_id (UUID):
        after (int | Unset):
        body (PublicChatTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicChatTicketCreated
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            conversation_id=conversation_id,
            client=client,
            body=body,
            after=after,
        )
    ).parsed
