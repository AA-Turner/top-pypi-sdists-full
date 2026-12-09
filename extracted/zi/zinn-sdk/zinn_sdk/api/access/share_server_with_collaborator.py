from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.server_collaborator import ServerCollaborator
from ...models.server_collaborator_create import ServerCollaboratorCreate
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ServerCollaboratorCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/collaborators".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ServerCollaborator | None:
    if response.status_code == 201:
        response_201 = ServerCollaborator.from_dict(response.json())

        return response_201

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
) -> Response[Error | ServerCollaborator]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ServerCollaboratorCreate,
) -> Response[Error | ServerCollaborator]:
    """Share this cloud server with one person.

     Grants one person access to this one server at one role (`viewer`, `operator` or `manager`),
    optionally until a date. ⛔ No role ever reaches billing, cancelling or deleting the server. A person
    already holding `server_collaborator` in this organisation is granted at once (`status: active`);
    everybody else is INVITED at that narrowing role (`status: pending`) and the grant activates when
    they accept by signing in as the invited address, which is their consent. The answer has the same
    shape whether or not the address has an account with us.

    Refusals carry their own `error.code`: `409` `SERVER_COLLABORATOR_ALREADY_GRANTED`,
    `SERVER_COLLABORATOR_ALREADY_A_MEMBER` (they hold another role here, so they cannot be limited to
    one server), `SERVER_COLLABORATOR_ALREADY_INVITED`, `SERVER_COLLABORATOR_INVITATION_PENDING`; `422`
    `SERVER_COLLABORATOR_EXPIRY_IN_THE_PAST`, `SERVER_COLLABORATOR_REASON_REQUIRED`,
    `SERVER_COLLABORATOR_UNKNOWN_ROLE`. Key on the code, never on the translated message.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ServerCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServerCollaborator]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ServerCollaboratorCreate,
) -> Error | ServerCollaborator | None:
    """Share this cloud server with one person.

     Grants one person access to this one server at one role (`viewer`, `operator` or `manager`),
    optionally until a date. ⛔ No role ever reaches billing, cancelling or deleting the server. A person
    already holding `server_collaborator` in this organisation is granted at once (`status: active`);
    everybody else is INVITED at that narrowing role (`status: pending`) and the grant activates when
    they accept by signing in as the invited address, which is their consent. The answer has the same
    shape whether or not the address has an account with us.

    Refusals carry their own `error.code`: `409` `SERVER_COLLABORATOR_ALREADY_GRANTED`,
    `SERVER_COLLABORATOR_ALREADY_A_MEMBER` (they hold another role here, so they cannot be limited to
    one server), `SERVER_COLLABORATOR_ALREADY_INVITED`, `SERVER_COLLABORATOR_INVITATION_PENDING`; `422`
    `SERVER_COLLABORATOR_EXPIRY_IN_THE_PAST`, `SERVER_COLLABORATOR_REASON_REQUIRED`,
    `SERVER_COLLABORATOR_UNKNOWN_ROLE`. Key on the code, never on the translated message.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ServerCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServerCollaborator
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ServerCollaboratorCreate,
) -> Response[Error | ServerCollaborator]:
    """Share this cloud server with one person.

     Grants one person access to this one server at one role (`viewer`, `operator` or `manager`),
    optionally until a date. ⛔ No role ever reaches billing, cancelling or deleting the server. A person
    already holding `server_collaborator` in this organisation is granted at once (`status: active`);
    everybody else is INVITED at that narrowing role (`status: pending`) and the grant activates when
    they accept by signing in as the invited address, which is their consent. The answer has the same
    shape whether or not the address has an account with us.

    Refusals carry their own `error.code`: `409` `SERVER_COLLABORATOR_ALREADY_GRANTED`,
    `SERVER_COLLABORATOR_ALREADY_A_MEMBER` (they hold another role here, so they cannot be limited to
    one server), `SERVER_COLLABORATOR_ALREADY_INVITED`, `SERVER_COLLABORATOR_INVITATION_PENDING`; `422`
    `SERVER_COLLABORATOR_EXPIRY_IN_THE_PAST`, `SERVER_COLLABORATOR_REASON_REQUIRED`,
    `SERVER_COLLABORATOR_UNKNOWN_ROLE`. Key on the code, never on the translated message.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ServerCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ServerCollaborator]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ServerCollaboratorCreate,
) -> Error | ServerCollaborator | None:
    """Share this cloud server with one person.

     Grants one person access to this one server at one role (`viewer`, `operator` or `manager`),
    optionally until a date. ⛔ No role ever reaches billing, cancelling or deleting the server. A person
    already holding `server_collaborator` in this organisation is granted at once (`status: active`);
    everybody else is INVITED at that narrowing role (`status: pending`) and the grant activates when
    they accept by signing in as the invited address, which is their consent. The answer has the same
    shape whether or not the address has an account with us.

    Refusals carry their own `error.code`: `409` `SERVER_COLLABORATOR_ALREADY_GRANTED`,
    `SERVER_COLLABORATOR_ALREADY_A_MEMBER` (they hold another role here, so they cannot be limited to
    one server), `SERVER_COLLABORATOR_ALREADY_INVITED`, `SERVER_COLLABORATOR_INVITATION_PENDING`; `422`
    `SERVER_COLLABORATOR_EXPIRY_IN_THE_PAST`, `SERVER_COLLABORATOR_REASON_REQUIRED`,
    `SERVER_COLLABORATOR_UNKNOWN_ROLE`. Key on the code, never on the translated message.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ServerCollaboratorCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ServerCollaborator
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
