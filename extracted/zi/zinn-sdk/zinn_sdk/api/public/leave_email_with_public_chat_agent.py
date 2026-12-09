from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_agent_lead_create import ChatAgentLeadCreate
from ...models.error import Error
from ...models.leave_email_with_public_chat_agent_response_201 import LeaveEmailWithPublicChatAgentResponse201
from ...types import Response


def _get_kwargs(
    public_key: str,
    *,
    body: ChatAgentLeadCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/chat-agents/{public_key}/leads".format(
            public_key=quote(str(public_key), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LeaveEmailWithPublicChatAgentResponse201 | None:
    if response.status_code == 201:
        response_201 = LeaveEmailWithPublicChatAgentResponse201.from_dict(response.json())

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
) -> Response[Error | LeaveEmailWithPublicChatAgentResponse201]:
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
    body: ChatAgentLeadCreate,
) -> Response[Error | LeaveEmailWithPublicChatAgentResponse201]:
    """A visitor leaves an email after the agent could not answer.

     The conversation must belong to this agent. Answers 404 for an unauthorised `Origin` or an unknown
    conversation, exactly as the messages route does, and 422 for an address that is not an email.

    Args:
        public_key (str):
        body (ChatAgentLeadCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeaveEmailWithPublicChatAgentResponse201]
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
    body: ChatAgentLeadCreate,
) -> Error | LeaveEmailWithPublicChatAgentResponse201 | None:
    """A visitor leaves an email after the agent could not answer.

     The conversation must belong to this agent. Answers 404 for an unauthorised `Origin` or an unknown
    conversation, exactly as the messages route does, and 422 for an address that is not an email.

    Args:
        public_key (str):
        body (ChatAgentLeadCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeaveEmailWithPublicChatAgentResponse201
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
    body: ChatAgentLeadCreate,
) -> Response[Error | LeaveEmailWithPublicChatAgentResponse201]:
    """A visitor leaves an email after the agent could not answer.

     The conversation must belong to this agent. Answers 404 for an unauthorised `Origin` or an unknown
    conversation, exactly as the messages route does, and 422 for an address that is not an email.

    Args:
        public_key (str):
        body (ChatAgentLeadCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeaveEmailWithPublicChatAgentResponse201]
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
    body: ChatAgentLeadCreate,
) -> Error | LeaveEmailWithPublicChatAgentResponse201 | None:
    """A visitor leaves an email after the agent could not answer.

     The conversation must belong to this agent. Answers 404 for an unauthorised `Origin` or an unknown
    conversation, exactly as the messages route does, and 422 for an address that is not an email.

    Args:
        public_key (str):
        body (ChatAgentLeadCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeaveEmailWithPublicChatAgentResponse201
    """

    return (
        await asyncio_detailed(
            public_key=public_key,
            client=client,
            body=body,
        )
    ).parsed
