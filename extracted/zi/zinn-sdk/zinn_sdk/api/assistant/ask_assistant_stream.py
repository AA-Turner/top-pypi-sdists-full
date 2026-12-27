from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.assistant_ask import AssistantAsk
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    conversation_id: UUID,
    *,
    body: AssistantAsk,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/assistant/conversations/{conversation_id}/messages/stream".format(
            conversation_id=quote(str(conversation_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AssistantAsk,
) -> Response[Error | str]:
    """Ask the assistant a question and stream its answer as it is written.

     The same ask as `askAssistant` (same body, same permission `tickets.reply`, same persisted turns),
    answered as **server-sent events** so the first words show in about a second instead of after the
    whole answer.

    Events, in order: `step` `{"key": "reading_account"}` at once, before any model call (the dashboard
    renders the key in the person's language), then `looking_up` and `writing_answer` as the answer gets
    there (ignore a key you do not know); `delta` `{"text": "..."}` zero or more times, a PREVIEW of the
    answer's prose; then exactly one of `done` (the persisted `AssistantMessage`, exactly what
    `askAssistant` returns, which REPLACES the preview because the guards after the model may change the
    text) or `error` (`{"status": 503, "error": {...}}`, the `Error` envelope `askAssistant` would
    return, with the same `ASSISTANT_*` codes). A `: keep-alive` comment is sent every 5 s while nothing
    else is. A stream that cannot finish ends with an `error` event of code `ASSISTANT_FAILED`, never in
    silence.

    Everything refused before the model is called (401, 403, 404, 422, 429) is refused as JSON, exactly
    as `askAssistant` refuses it, and no stream starts.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AssistantAsk,
) -> Error | str | None:
    """Ask the assistant a question and stream its answer as it is written.

     The same ask as `askAssistant` (same body, same permission `tickets.reply`, same persisted turns),
    answered as **server-sent events** so the first words show in about a second instead of after the
    whole answer.

    Events, in order: `step` `{"key": "reading_account"}` at once, before any model call (the dashboard
    renders the key in the person's language), then `looking_up` and `writing_answer` as the answer gets
    there (ignore a key you do not know); `delta` `{"text": "..."}` zero or more times, a PREVIEW of the
    answer's prose; then exactly one of `done` (the persisted `AssistantMessage`, exactly what
    `askAssistant` returns, which REPLACES the preview because the guards after the model may change the
    text) or `error` (`{"status": 503, "error": {...}}`, the `Error` envelope `askAssistant` would
    return, with the same `ASSISTANT_*` codes). A `: keep-alive` comment is sent every 5 s while nothing
    else is. A stream that cannot finish ends with an `error` event of code `ASSISTANT_FAILED`, never in
    silence.

    Everything refused before the model is called (401, 403, 404, 422, 429) is refused as JSON, exactly
    as `askAssistant` refuses it, and no stream starts.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        conversation_id=conversation_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AssistantAsk,
) -> Response[Error | str]:
    """Ask the assistant a question and stream its answer as it is written.

     The same ask as `askAssistant` (same body, same permission `tickets.reply`, same persisted turns),
    answered as **server-sent events** so the first words show in about a second instead of after the
    whole answer.

    Events, in order: `step` `{"key": "reading_account"}` at once, before any model call (the dashboard
    renders the key in the person's language), then `looking_up` and `writing_answer` as the answer gets
    there (ignore a key you do not know); `delta` `{"text": "..."}` zero or more times, a PREVIEW of the
    answer's prose; then exactly one of `done` (the persisted `AssistantMessage`, exactly what
    `askAssistant` returns, which REPLACES the preview because the guards after the model may change the
    text) or `error` (`{"status": 503, "error": {...}}`, the `Error` envelope `askAssistant` would
    return, with the same `ASSISTANT_*` codes). A `: keep-alive` comment is sent every 5 s while nothing
    else is. A stream that cannot finish ends with an `error` event of code `ASSISTANT_FAILED`, never in
    silence.

    Everything refused before the model is called (401, 403, 404, 422, 429) is refused as JSON, exactly
    as `askAssistant` refuses it, and no stream starts.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        conversation_id=conversation_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    conversation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AssistantAsk,
) -> Error | str | None:
    """Ask the assistant a question and stream its answer as it is written.

     The same ask as `askAssistant` (same body, same permission `tickets.reply`, same persisted turns),
    answered as **server-sent events** so the first words show in about a second instead of after the
    whole answer.

    Events, in order: `step` `{"key": "reading_account"}` at once, before any model call (the dashboard
    renders the key in the person's language), then `looking_up` and `writing_answer` as the answer gets
    there (ignore a key you do not know); `delta` `{"text": "..."}` zero or more times, a PREVIEW of the
    answer's prose; then exactly one of `done` (the persisted `AssistantMessage`, exactly what
    `askAssistant` returns, which REPLACES the preview because the guards after the model may change the
    text) or `error` (`{"status": 503, "error": {...}}`, the `Error` envelope `askAssistant` would
    return, with the same `ASSISTANT_*` codes). A `: keep-alive` comment is sent every 5 s while nothing
    else is. A stream that cannot finish ends with an `error` event of code `ASSISTANT_FAILED`, never in
    silence.

    Everything refused before the model is called (401, 403, 404, 422, 429) is refused as JSON, exactly
    as `askAssistant` refuses it, and no stream starts.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            conversation_id=conversation_id,
            client=client,
            body=body,
        )
    ).parsed
