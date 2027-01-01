from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.instance import Instance
from ...models.instance_changes import InstanceChanges
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.precondition_failed import PreconditionFailed
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    id: str,
    instance: str,
    *,
    body: InstanceChanges,
    if_match: str | Unset = UNSET,
    if_schema_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    if not isinstance(if_schema_match, Unset):
        headers["If-Schema-Match"] = if_schema_match

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/graph/entities/{id}/instances/{instance}".format(
            id=quote(str(id), safe=""),
            instance=quote(str(instance), safe=""),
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
    | Instance
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 200:
        response_200 = Instance.from_dict(response.json())

        return response_200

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

    if response.status_code == 412:
        response_412 = PreconditionFailed.from_dict(response.json())

        return response_412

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
    Conflict
    | Forbidden
    | Instance
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    instance: str,
    *,
    client: AuthenticatedClient | Client,
    body: InstanceChanges,
    if_match: str | Unset = UNSET,
    if_schema_match: str | Unset = UNSET,
) -> Response[
    Conflict
    | Forbidden
    | Instance
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
]:
    """Changes an instance, a move included (a change of the verb that attaches
    it). With `If-Match`, only if it is still at that version (412
    otherwise).

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        instance (str): A node's ID: its entity's prefix and a UUIDv7.
        if_match (str | Unset):
        if_schema_match (str | Unset):
        body (InstanceChanges): Changes to an instance: only what is given changes; `null` clears
            an
            optional value; for each verb in `links`, its links are replaced by those
            given (a move is a change of the verb that attaches it), other verbs left
            as they are.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | Instance | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        instance=instance,
        body=body,
        if_match=if_match,
        if_schema_match=if_schema_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    instance: str,
    *,
    client: AuthenticatedClient | Client,
    body: InstanceChanges,
    if_match: str | Unset = UNSET,
    if_schema_match: str | Unset = UNSET,
) -> (
    Conflict
    | Forbidden
    | Instance
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | None
):
    """Changes an instance, a move included (a change of the verb that attaches
    it). With `If-Match`, only if it is still at that version (412
    otherwise).

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        instance (str): A node's ID: its entity's prefix and a UUIDv7.
        if_match (str | Unset):
        if_schema_match (str | Unset):
        body (InstanceChanges): Changes to an instance: only what is given changes; `null` clears
            an
            optional value; for each verb in `links`, its links are replaced by those
            given (a move is a change of the verb that attaches it), other verbs left
            as they are.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | Instance | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        instance=instance,
        client=client,
        body=body,
        if_match=if_match,
        if_schema_match=if_schema_match,
    ).parsed


async def asyncio_detailed(
    id: str,
    instance: str,
    *,
    client: AuthenticatedClient | Client,
    body: InstanceChanges,
    if_match: str | Unset = UNSET,
    if_schema_match: str | Unset = UNSET,
) -> Response[
    Conflict
    | Forbidden
    | Instance
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
]:
    """Changes an instance, a move included (a change of the verb that attaches
    it). With `If-Match`, only if it is still at that version (412
    otherwise).

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        instance (str): A node's ID: its entity's prefix and a UUIDv7.
        if_match (str | Unset):
        if_schema_match (str | Unset):
        body (InstanceChanges): Changes to an instance: only what is given changes; `null` clears
            an
            optional value; for each verb in `links`, its links are replaced by those
            given (a move is a change of the verb that attaches it), other verbs left
            as they are.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | Instance | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        instance=instance,
        body=body,
        if_match=if_match,
        if_schema_match=if_schema_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    instance: str,
    *,
    client: AuthenticatedClient | Client,
    body: InstanceChanges,
    if_match: str | Unset = UNSET,
    if_schema_match: str | Unset = UNSET,
) -> (
    Conflict
    | Forbidden
    | Instance
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | None
):
    """Changes an instance, a move included (a change of the verb that attaches
    it). With `If-Match`, only if it is still at that version (412
    otherwise).

    Args:
        id (str): An entity's key: a snake_case word, its instances' entity, never changed; a
            workspace's starts with `x_`.
        instance (str): A node's ID: its entity's prefix and a UUIDv7.
        if_match (str | Unset):
        if_schema_match (str | Unset):
        body (InstanceChanges): Changes to an instance: only what is given changes; `null` clears
            an
            optional value; for each verb in `links`, its links are replaced by those
            given (a move is a change of the verb that attaches it), other verbs left
            as they are.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | Instance | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            instance=instance,
            client=client,
            body=body,
            if_match=if_match,
            if_schema_match=if_schema_match,
        )
    ).parsed
