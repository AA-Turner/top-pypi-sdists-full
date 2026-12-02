from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_agent_message import MigrationAgentMessage
from ...models.migration_agent_reply import MigrationAgentReply
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: MigrationAgentMessage,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/migrations/agent/customers/{org_id}".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationAgentReply | None:
    if response.status_code == 200:
        response_200 = MigrationAgentReply.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MigrationAgentReply]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationAgentMessage,
) -> Response[Error | MigrationAgentReply]:
    """Run the AI migration agent on a customer's behalf. Staff only.

     The same agent the customer has, driven by an operator against one named customer. Requires
    `customer.view` through a staff organisation to ask at all; what the agent may then **do** is
    decided per action against the staff permissions the operator actually holds, so an operator who
    cannot import a site does not get an agent that offers to.

    The conversation is recorded with `opened_by: staff` and every action it takes is audited against
    the operator, the customer and the conversation — a customer must never find a migration they did
    not start with nothing on the record saying where it came from.

    Args:
        org_id (UUID):
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationAgentReply]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationAgentMessage,
) -> Error | MigrationAgentReply | None:
    """Run the AI migration agent on a customer's behalf. Staff only.

     The same agent the customer has, driven by an operator against one named customer. Requires
    `customer.view` through a staff organisation to ask at all; what the agent may then **do** is
    decided per action against the staff permissions the operator actually holds, so an operator who
    cannot import a site does not get an agent that offers to.

    The conversation is recorded with `opened_by: staff` and every action it takes is audited against
    the operator, the customer and the conversation — a customer must never find a migration they did
    not start with nothing on the record saying where it came from.

    Args:
        org_id (UUID):
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationAgentReply
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationAgentMessage,
) -> Response[Error | MigrationAgentReply]:
    """Run the AI migration agent on a customer's behalf. Staff only.

     The same agent the customer has, driven by an operator against one named customer. Requires
    `customer.view` through a staff organisation to ask at all; what the agent may then **do** is
    decided per action against the staff permissions the operator actually holds, so an operator who
    cannot import a site does not get an agent that offers to.

    The conversation is recorded with `opened_by: staff` and every action it takes is audited against
    the operator, the customer and the conversation — a customer must never find a migration they did
    not start with nothing on the record saying where it came from.

    Args:
        org_id (UUID):
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationAgentReply]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationAgentMessage,
) -> Error | MigrationAgentReply | None:
    """Run the AI migration agent on a customer's behalf. Staff only.

     The same agent the customer has, driven by an operator against one named customer. Requires
    `customer.view` through a staff organisation to ask at all; what the agent may then **do** is
    decided per action against the staff permissions the operator actually holds, so an operator who
    cannot import a site does not get an agent that offers to.

    The conversation is recorded with `opened_by: staff` and every action it takes is audited against
    the operator, the customer and the conversation — a customer must never find a migration they did
    not start with nothing on the record saying where it came from.

    Args:
        org_id (UUID):
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationAgentReply
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
