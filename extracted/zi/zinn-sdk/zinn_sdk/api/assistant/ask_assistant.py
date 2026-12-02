from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.assistant_ask import AssistantAsk
from ...models.assistant_message import AssistantMessage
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
        "url": "/v1/assistant/conversations/{conversation_id}/messages".format(
            conversation_id=quote(str(conversation_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AssistantMessage | Error | None:
    if response.status_code == 201:
        response_201 = AssistantMessage.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AssistantMessage | Error]:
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
) -> Response[AssistantMessage | Error]:
    """Ask the assistant a question and get its answer.

     Synchronous: one request, two persisted turns, and the answer in the response. ⛔ Not `202` with a
    poll — §2.16 forbids an interactive path behind a job queue, and a chat that answers on the next
    poll is not a chat. Expect several seconds.

    The answer is grounded in **published knowledge-base articles** and, when `site_id` names one of
    your own sites, that site's health as read from our monitoring database. It cannot see another
    tenant's data, an unpublished draft, or a staff internal note — those are excluded by what the
    engine fetches, not by asking the model. It **cannot act**: no tool on this path changes anything.

    A `503` is a refusal fit to show the customer, and its `error_code` distinguishes the reasons —
    `ASSISTANT_DAILY_LIMIT`, `ASSISTANT_DISABLED`, `ASSISTANT_FAILED`, `ASSISTANT_UNAVAILABLE`. ⭐ Four,
    not six: an empty or over-long question is refused by validation as a `422` before anything is
    spent, so its code never reaches this response. Requires `tickets.reply`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistantMessage | Error]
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
) -> AssistantMessage | Error | None:
    """Ask the assistant a question and get its answer.

     Synchronous: one request, two persisted turns, and the answer in the response. ⛔ Not `202` with a
    poll — §2.16 forbids an interactive path behind a job queue, and a chat that answers on the next
    poll is not a chat. Expect several seconds.

    The answer is grounded in **published knowledge-base articles** and, when `site_id` names one of
    your own sites, that site's health as read from our monitoring database. It cannot see another
    tenant's data, an unpublished draft, or a staff internal note — those are excluded by what the
    engine fetches, not by asking the model. It **cannot act**: no tool on this path changes anything.

    A `503` is a refusal fit to show the customer, and its `error_code` distinguishes the reasons —
    `ASSISTANT_DAILY_LIMIT`, `ASSISTANT_DISABLED`, `ASSISTANT_FAILED`, `ASSISTANT_UNAVAILABLE`. ⭐ Four,
    not six: an empty or over-long question is refused by validation as a `422` before anything is
    spent, so its code never reaches this response. Requires `tickets.reply`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistantMessage | Error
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
) -> Response[AssistantMessage | Error]:
    """Ask the assistant a question and get its answer.

     Synchronous: one request, two persisted turns, and the answer in the response. ⛔ Not `202` with a
    poll — §2.16 forbids an interactive path behind a job queue, and a chat that answers on the next
    poll is not a chat. Expect several seconds.

    The answer is grounded in **published knowledge-base articles** and, when `site_id` names one of
    your own sites, that site's health as read from our monitoring database. It cannot see another
    tenant's data, an unpublished draft, or a staff internal note — those are excluded by what the
    engine fetches, not by asking the model. It **cannot act**: no tool on this path changes anything.

    A `503` is a refusal fit to show the customer, and its `error_code` distinguishes the reasons —
    `ASSISTANT_DAILY_LIMIT`, `ASSISTANT_DISABLED`, `ASSISTANT_FAILED`, `ASSISTANT_UNAVAILABLE`. ⭐ Four,
    not six: an empty or over-long question is refused by validation as a `422` before anything is
    spent, so its code never reaches this response. Requires `tickets.reply`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AssistantMessage | Error]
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
) -> AssistantMessage | Error | None:
    """Ask the assistant a question and get its answer.

     Synchronous: one request, two persisted turns, and the answer in the response. ⛔ Not `202` with a
    poll — §2.16 forbids an interactive path behind a job queue, and a chat that answers on the next
    poll is not a chat. Expect several seconds.

    The answer is grounded in **published knowledge-base articles** and, when `site_id` names one of
    your own sites, that site's health as read from our monitoring database. It cannot see another
    tenant's data, an unpublished draft, or a staff internal note — those are excluded by what the
    engine fetches, not by asking the model. It **cannot act**: no tool on this path changes anything.

    A `503` is a refusal fit to show the customer, and its `error_code` distinguishes the reasons —
    `ASSISTANT_DAILY_LIMIT`, `ASSISTANT_DISABLED`, `ASSISTANT_FAILED`, `ASSISTANT_UNAVAILABLE`. ⭐ Four,
    not six: an empty or over-long question is refused by validation as a `422` before anything is
    spent, so its code never reaches this response. Requires `tickets.reply`.

    Args:
        conversation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AssistantAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AssistantMessage | Error
    """

    return (
        await asyncio_detailed(
            conversation_id=conversation_id,
            client=client,
            body=body,
        )
    ).parsed
