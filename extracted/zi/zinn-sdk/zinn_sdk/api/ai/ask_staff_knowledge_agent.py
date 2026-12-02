from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ask_staff_knowledge_agent_body import AskStaffKnowledgeAgentBody
from ...models.error import Error
from ...models.staff_knowledge_answer import StaffKnowledgeAnswer
from ...types import Response


def _get_kwargs(
    *,
    body: AskStaffKnowledgeAgentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/agent/knowledge/ask",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffKnowledgeAnswer | None:
    if response.status_code == 200:
        response_200 = StaffKnowledgeAnswer.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StaffKnowledgeAnswer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AskStaffKnowledgeAgentBody,
) -> Response[Error | StaffKnowledgeAnswer]:
    """Ask the staff AI about any product line, plan, protection or WordPress plugin.

     docs/946 L7. Answers from the LIVE catalogue (every public line, plan, price and
    entitlement as billing has them now) and from published knowledge-base articles of both
    audiences — including every plugin article (Tranzly, Page Builder Sandwich, Zinn® Cache,
    Zinn® Chat, Zinn® Translate…). Read-only; metered on the platform's own scope; audited
    (`agent.staff.knowledge_answered`); a provider failure is classified (§2.57). Staff only
    (`platform.observability.read`).

    Args:
        body (AskStaffKnowledgeAgentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffKnowledgeAnswer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AskStaffKnowledgeAgentBody,
) -> Error | StaffKnowledgeAnswer | None:
    """Ask the staff AI about any product line, plan, protection or WordPress plugin.

     docs/946 L7. Answers from the LIVE catalogue (every public line, plan, price and
    entitlement as billing has them now) and from published knowledge-base articles of both
    audiences — including every plugin article (Tranzly, Page Builder Sandwich, Zinn® Cache,
    Zinn® Chat, Zinn® Translate…). Read-only; metered on the platform's own scope; audited
    (`agent.staff.knowledge_answered`); a provider failure is classified (§2.57). Staff only
    (`platform.observability.read`).

    Args:
        body (AskStaffKnowledgeAgentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffKnowledgeAnswer
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AskStaffKnowledgeAgentBody,
) -> Response[Error | StaffKnowledgeAnswer]:
    """Ask the staff AI about any product line, plan, protection or WordPress plugin.

     docs/946 L7. Answers from the LIVE catalogue (every public line, plan, price and
    entitlement as billing has them now) and from published knowledge-base articles of both
    audiences — including every plugin article (Tranzly, Page Builder Sandwich, Zinn® Cache,
    Zinn® Chat, Zinn® Translate…). Read-only; metered on the platform's own scope; audited
    (`agent.staff.knowledge_answered`); a provider failure is classified (§2.57). Staff only
    (`platform.observability.read`).

    Args:
        body (AskStaffKnowledgeAgentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffKnowledgeAnswer]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AskStaffKnowledgeAgentBody,
) -> Error | StaffKnowledgeAnswer | None:
    """Ask the staff AI about any product line, plan, protection or WordPress plugin.

     docs/946 L7. Answers from the LIVE catalogue (every public line, plan, price and
    entitlement as billing has them now) and from published knowledge-base articles of both
    audiences — including every plugin article (Tranzly, Page Builder Sandwich, Zinn® Cache,
    Zinn® Chat, Zinn® Translate…). Read-only; metered on the platform's own scope; audited
    (`agent.staff.knowledge_answered`); a provider failure is classified (§2.57). Staff only
    (`platform.observability.read`).

    Args:
        body (AskStaffKnowledgeAgentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffKnowledgeAnswer
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
