from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_agent_answer import ChatAgentAnswer
from ...models.chat_agent_ask import ChatAgentAsk
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    public_key: str,
    *,
    body: ChatAgentAsk,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/chat-agents/{public_key}/messages".format(
            public_key=quote(str(public_key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ChatAgentAnswer | Error | None:
    if response.status_code == 200:
        response_200 = ChatAgentAnswer.from_dict(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ChatAgentAnswer | Error]:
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
    body: ChatAgentAsk,
) -> Response[ChatAgentAnswer | Error]:
    """One visitor turn — a question, and the answer from that site's own pages.

     The agent answers **only** from content belonging to this one site. That is enforced in the database
    query, not by instructing the model, so there is no phrasing a visitor can use to reach another
    customer's content.

    `handoff_suggested` is its own field and is **not** an error. It is `true` when the agent could not
    find the answer on the site — nothing is broken, those pages simply do not say — and the right
    response is to offer a person, never a guess.

    `refusal` is present only when the turn was refused rather than answered, and names the class so a
    widget can render the right thing: `provider_outage`, `credential_problem`, `refused` (a deliberate
    decline, such as a monthly cap reached) or `unavailable` (our fault, and no vendor is named).

    Answers 404 for an unauthorised `Origin`, exactly as the config route does and for the same reason.

    Args:
        public_key (str):
        body (ChatAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgentAnswer | Error]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: ChatAgentAsk,
) -> ChatAgentAnswer | Error | None:
    """One visitor turn — a question, and the answer from that site's own pages.

     The agent answers **only** from content belonging to this one site. That is enforced in the database
    query, not by instructing the model, so there is no phrasing a visitor can use to reach another
    customer's content.

    `handoff_suggested` is its own field and is **not** an error. It is `true` when the agent could not
    find the answer on the site — nothing is broken, those pages simply do not say — and the right
    response is to offer a person, never a guess.

    `refusal` is present only when the turn was refused rather than answered, and names the class so a
    widget can render the right thing: `provider_outage`, `credential_problem`, `refused` (a deliberate
    decline, such as a monthly cap reached) or `unavailable` (our fault, and no vendor is named).

    Answers 404 for an unauthorised `Origin`, exactly as the config route does and for the same reason.

    Args:
        public_key (str):
        body (ChatAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgentAnswer | Error
    """

    return sync_detailed(
        public_key=public_key,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: ChatAgentAsk,
) -> Response[ChatAgentAnswer | Error]:
    """One visitor turn — a question, and the answer from that site's own pages.

     The agent answers **only** from content belonging to this one site. That is enforced in the database
    query, not by instructing the model, so there is no phrasing a visitor can use to reach another
    customer's content.

    `handoff_suggested` is its own field and is **not** an error. It is `true` when the agent could not
    find the answer on the site — nothing is broken, those pages simply do not say — and the right
    response is to offer a person, never a guess.

    `refusal` is present only when the turn was refused rather than answered, and names the class so a
    widget can render the right thing: `provider_outage`, `credential_problem`, `refused` (a deliberate
    decline, such as a monthly cap reached) or `unavailable` (our fault, and no vendor is named).

    Answers 404 for an unauthorised `Origin`, exactly as the config route does and for the same reason.

    Args:
        public_key (str):
        body (ChatAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatAgentAnswer | Error]
    """

    kwargs = _get_kwargs(
        public_key=public_key,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    public_key: str,
    *,
    client: AuthenticatedClient | Client,
    body: ChatAgentAsk,
) -> ChatAgentAnswer | Error | None:
    """One visitor turn — a question, and the answer from that site's own pages.

     The agent answers **only** from content belonging to this one site. That is enforced in the database
    query, not by instructing the model, so there is no phrasing a visitor can use to reach another
    customer's content.

    `handoff_suggested` is its own field and is **not** an error. It is `true` when the agent could not
    find the answer on the site — nothing is broken, those pages simply do not say — and the right
    response is to offer a person, never a guess.

    `refusal` is present only when the turn was refused rather than answered, and names the class so a
    widget can render the right thing: `provider_outage`, `credential_problem`, `refused` (a deliberate
    decline, such as a monthly cap reached) or `unavailable` (our fault, and no vendor is named).

    Answers 404 for an unauthorised `Origin`, exactly as the config route does and for the same reason.

    Args:
        public_key (str):
        body (ChatAgentAsk):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatAgentAnswer | Error
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            client=client,
            body=body,
        )
    ).parsed
