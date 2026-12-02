from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ide_chat_ask import IdeChatAsk
from ...models.ide_chat_turn import IdeChatTurn
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: IdeChatAsk,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ide-chat".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | IdeChatTurn | None:
    if response.status_code == 200:
        response_200 = IdeChatTurn.from_dict(response.json())

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | IdeChatTurn]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeChatAsk,
) -> Response[Error | IdeChatTurn]:
    """One turn of the web editor's AI chat.

     The conversation panel inside the site's web editor. Unlike `askSiteIdeAssistant` — which answers
    one question about one file — this carries a transcript and a catalogue of **tools** the editor is
    willing to run, so the assistant can answer questions about the customer's own hosting rather than
    only about their code.

    Authenticated by the same signed, site-bound grant as the rest of the editor's endpoints, and
    metered to the same organisation on the same `web_ide` surface. The model is the organisation's own
    choice, or the cheapest priced one when they have expressed none — Claude, ChatGPT, Gemini or Grok,
    funded from Zinn® credit or the customer's own provider key.

    **The engine never runs a tool.** When the model asks for one, the response carries `tool_calls` and
    an empty `answer`, and the conversation is unfinished: the editor invokes them through its own MCP
    client — where the customer's confirmation happens for anything destructive, and where the MCP
    server's write gate and spend caps apply — and posts the results back on the next turn. A response
    with an empty `answer` and no `tool_calls` is never returned; that is a `422` carrying its own
    sentence, because the call was paid for either way and a blank panel is indistinguishable from a
    broken one.

    The transcript is authored inside the customer's own jail, so it is treated as data: roles are
    mapped from a closed set, the tool list is bounded and coerced, and a malformed tool is dropped
    rather than offered.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeChatAsk): One turn of the editor's chat, with the tools the editor can run.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeChatTurn]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeChatAsk,
) -> Error | IdeChatTurn | None:
    """One turn of the web editor's AI chat.

     The conversation panel inside the site's web editor. Unlike `askSiteIdeAssistant` — which answers
    one question about one file — this carries a transcript and a catalogue of **tools** the editor is
    willing to run, so the assistant can answer questions about the customer's own hosting rather than
    only about their code.

    Authenticated by the same signed, site-bound grant as the rest of the editor's endpoints, and
    metered to the same organisation on the same `web_ide` surface. The model is the organisation's own
    choice, or the cheapest priced one when they have expressed none — Claude, ChatGPT, Gemini or Grok,
    funded from Zinn® credit or the customer's own provider key.

    **The engine never runs a tool.** When the model asks for one, the response carries `tool_calls` and
    an empty `answer`, and the conversation is unfinished: the editor invokes them through its own MCP
    client — where the customer's confirmation happens for anything destructive, and where the MCP
    server's write gate and spend caps apply — and posts the results back on the next turn. A response
    with an empty `answer` and no `tool_calls` is never returned; that is a `422` carrying its own
    sentence, because the call was paid for either way and a blank panel is indistinguishable from a
    broken one.

    The transcript is authored inside the customer's own jail, so it is treated as data: roles are
    mapped from a closed set, the tool list is bounded and coerced, and a malformed tool is dropped
    rather than offered.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeChatAsk): One turn of the editor's chat, with the tools the editor can run.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeChatTurn
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeChatAsk,
) -> Response[Error | IdeChatTurn]:
    """One turn of the web editor's AI chat.

     The conversation panel inside the site's web editor. Unlike `askSiteIdeAssistant` — which answers
    one question about one file — this carries a transcript and a catalogue of **tools** the editor is
    willing to run, so the assistant can answer questions about the customer's own hosting rather than
    only about their code.

    Authenticated by the same signed, site-bound grant as the rest of the editor's endpoints, and
    metered to the same organisation on the same `web_ide` surface. The model is the organisation's own
    choice, or the cheapest priced one when they have expressed none — Claude, ChatGPT, Gemini or Grok,
    funded from Zinn® credit or the customer's own provider key.

    **The engine never runs a tool.** When the model asks for one, the response carries `tool_calls` and
    an empty `answer`, and the conversation is unfinished: the editor invokes them through its own MCP
    client — where the customer's confirmation happens for anything destructive, and where the MCP
    server's write gate and spend caps apply — and posts the results back on the next turn. A response
    with an empty `answer` and no `tool_calls` is never returned; that is a `422` carrying its own
    sentence, because the call was paid for either way and a blank panel is indistinguishable from a
    broken one.

    The transcript is authored inside the customer's own jail, so it is treated as data: roles are
    mapped from a closed set, the tool list is bounded and coerced, and a malformed tool is dropped
    rather than offered.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeChatAsk): One turn of the editor's chat, with the tools the editor can run.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IdeChatTurn]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: IdeChatAsk,
) -> Error | IdeChatTurn | None:
    """One turn of the web editor's AI chat.

     The conversation panel inside the site's web editor. Unlike `askSiteIdeAssistant` — which answers
    one question about one file — this carries a transcript and a catalogue of **tools** the editor is
    willing to run, so the assistant can answer questions about the customer's own hosting rather than
    only about their code.

    Authenticated by the same signed, site-bound grant as the rest of the editor's endpoints, and
    metered to the same organisation on the same `web_ide` surface. The model is the organisation's own
    choice, or the cheapest priced one when they have expressed none — Claude, ChatGPT, Gemini or Grok,
    funded from Zinn® credit or the customer's own provider key.

    **The engine never runs a tool.** When the model asks for one, the response carries `tool_calls` and
    an empty `answer`, and the conversation is unfinished: the editor invokes them through its own MCP
    client — where the customer's confirmation happens for anything destructive, and where the MCP
    server's write gate and spend caps apply — and posts the results back on the next turn. A response
    with an empty `answer` and no `tool_calls` is never returned; that is a `422` carrying its own
    sentence, because the call was paid for either way and a blank panel is indistinguishable from a
    broken one.

    The transcript is authored inside the customer's own jail, so it is treated as data: roles are
    mapped from a closed set, the tool list is bounded and coerced, and a malformed tool is dropped
    rather than offered.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IdeChatAsk): One turn of the editor's chat, with the tools the editor can run.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IdeChatTurn
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
