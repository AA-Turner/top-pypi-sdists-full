from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.approvals_request import ApprovalsRequest
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.sent_message import SentMessage
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    *,
    body: ApprovalsRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/conversations/{id}/approvals".format(
            id=quote(str(id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | SentMessage
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 202:
        response_202 = SentMessage.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Conflict | Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ApprovalsRequest,
) -> Response[
    Conflict | Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized
]:
    """Decides on the tool calls the agent waits on (docs/adr/0021): the agent
    asks before each tool call, and its turn ends `waiting` with the calls in
    `approvals`. The decisions enter the inbox and the record
    (`person.approved`) as a message does, and run as a turn of its own. A
    message sent instead refuses every call that waits, and the model reads
    it. `409` when no tool call waits for a decision; `400` when `always`
    answers a call with a `question`, which its tool asks at each run.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ApprovalsRequest): The person's decisions on the tool calls the agent waits on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ApprovalsRequest,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | SentMessage
    | ServerError
    | Unauthorized
    | None
):
    """Decides on the tool calls the agent waits on (docs/adr/0021): the agent
    asks before each tool call, and its turn ends `waiting` with the calls in
    `approvals`. The decisions enter the inbox and the record
    (`person.approved`) as a message does, and run as a turn of its own. A
    message sent instead refuses every call that waits, and the model reads
    it. `409` when no tool call waits for a decision; `400` when `always`
    answers a call with a `question`, which its tool asks at each run.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ApprovalsRequest): The person's decisions on the tool calls the agent waits on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ApprovalsRequest,
) -> Response[
    Conflict | Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized
]:
    """Decides on the tool calls the agent waits on (docs/adr/0021): the agent
    asks before each tool call, and its turn ends `waiting` with the calls in
    `approvals`. The decisions enter the inbox and the record
    (`person.approved`) as a message does, and run as a turn of its own. A
    message sent instead refuses every call that waits, and the model reads
    it. `409` when no tool call waits for a decision; `400` when `always`
    answers a call with a `question`, which its tool asks at each run.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ApprovalsRequest): The person's decisions on the tool calls the agent waits on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ApprovalsRequest,
) -> (
    Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | SentMessage
    | ServerError
    | Unauthorized
    | None
):
    """Decides on the tool calls the agent waits on (docs/adr/0021): the agent
    asks before each tool call, and its turn ends `waiting` with the calls in
    `approvals`. The decisions enter the inbox and the record
    (`person.approved`) as a message does, and run as a turn of its own. A
    message sent instead refuses every call that waits, and the model reads
    it. `409` when no tool call waits for a decision; `400` when `always`
    answers a call with a `question`, which its tool asks at each run.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ApprovalsRequest): The person's decisions on the tool calls the agent waits on.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | SentMessage | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
