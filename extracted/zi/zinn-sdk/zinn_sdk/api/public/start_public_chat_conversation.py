from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_chat_message_create import PublicChatMessageCreate
from ...models.public_chat_started import PublicChatStarted
from ...types import UNSET, Response, Unset


def _get_kwargs(
    public_key: str,
    *,
    body: PublicChatMessageCreate,
    x_zinn_probe_token: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_probe_token, Unset):
        headers["X-Zinn-Probe-Token"] = str(x_zinn_probe_token)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/chat/{public_key}/conversations".format(
            public_key=quote(str(public_key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PublicChatStarted | None:
    if response.status_code == 201:
        response_201 = PublicChatStarted.from_dict(response.json())

        return response_201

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
) -> Response[Error | PublicChatStarted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatMessageCreate,
    x_zinn_probe_token: str | Unset = UNSET,
) -> Response[Error | PublicChatStarted]:
    """A visitor says something for the first time.

     **Anonymous.** Opens a conversation and writes the visitor's first message, then lets the assistant
    answer it inline if the customer has AI switched on.

    The response carries a `visitorToken` **once and never again**. It is a bearer secret — the only
    thing standing between one visitor and another's transcript on the same site — so the widget keeps
    it in the visitor's own storage and presents it in `X-Zinn-Chat-Token` on every subsequent call. It
    is never accepted in a query string, because a query string is written to every access log.

    Our own proof walks send `X-Zinn-Probe-Token`. When it matches the platform's live-probe secret
    exactly, the conversation is marked as test traffic: it never sends a "Missed chat" email and never
    alerts staff. Any other value, or no configured secret, changes nothing.

    Args:
        public_key (str):
        x_zinn_probe_token (str | Unset):
        body (PublicChatMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatStarted]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        body=body,
        x_zinn_probe_token=x_zinn_probe_token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatMessageCreate,
    x_zinn_probe_token: str | Unset = UNSET,
) -> Error | PublicChatStarted | None:
    """A visitor says something for the first time.

     **Anonymous.** Opens a conversation and writes the visitor's first message, then lets the assistant
    answer it inline if the customer has AI switched on.

    The response carries a `visitorToken` **once and never again**. It is a bearer secret — the only
    thing standing between one visitor and another's transcript on the same site — so the widget keeps
    it in the visitor's own storage and presents it in `X-Zinn-Chat-Token` on every subsequent call. It
    is never accepted in a query string, because a query string is written to every access log.

    Our own proof walks send `X-Zinn-Probe-Token`. When it matches the platform's live-probe secret
    exactly, the conversation is marked as test traffic: it never sends a "Missed chat" email and never
    alerts staff. Any other value, or no configured secret, changes nothing.

    Args:
        public_key (str):
        x_zinn_probe_token (str | Unset):
        body (PublicChatMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicChatStarted
    """

    return sync_detailed(
        public_key=public_key,
        client=client,
        body=body,
        x_zinn_probe_token=x_zinn_probe_token,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatMessageCreate,
    x_zinn_probe_token: str | Unset = UNSET,
) -> Response[Error | PublicChatStarted]:
    """A visitor says something for the first time.

     **Anonymous.** Opens a conversation and writes the visitor's first message, then lets the assistant
    answer it inline if the customer has AI switched on.

    The response carries a `visitorToken` **once and never again**. It is a bearer secret — the only
    thing standing between one visitor and another's transcript on the same site — so the widget keeps
    it in the visitor's own storage and presents it in `X-Zinn-Chat-Token` on every subsequent call. It
    is never accepted in a query string, because a query string is written to every access log.

    Our own proof walks send `X-Zinn-Probe-Token`. When it matches the platform's live-probe secret
    exactly, the conversation is marked as test traffic: it never sends a "Missed chat" email and never
    alerts staff. Any other value, or no configured secret, changes nothing.

    Args:
        public_key (str):
        x_zinn_probe_token (str | Unset):
        body (PublicChatMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicChatStarted]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        body=body,
        x_zinn_probe_token=x_zinn_probe_token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicChatMessageCreate,
    x_zinn_probe_token: str | Unset = UNSET,
) -> Error | PublicChatStarted | None:
    """A visitor says something for the first time.

     **Anonymous.** Opens a conversation and writes the visitor's first message, then lets the assistant
    answer it inline if the customer has AI switched on.

    The response carries a `visitorToken` **once and never again**. It is a bearer secret — the only
    thing standing between one visitor and another's transcript on the same site — so the widget keeps
    it in the visitor's own storage and presents it in `X-Zinn-Chat-Token` on every subsequent call. It
    is never accepted in a query string, because a query string is written to every access log.

    Our own proof walks send `X-Zinn-Probe-Token`. When it matches the platform's live-probe secret
    exactly, the conversation is marked as test traffic: it never sends a "Missed chat" email and never
    alerts staff. Any other value, or no configured secret, changes nothing.

    Args:
        public_key (str):
        x_zinn_probe_token (str | Unset):
        body (PublicChatMessageCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicChatStarted
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            client=client,
            body=body,
            x_zinn_probe_token=x_zinn_probe_token,
        )
    ).parsed
