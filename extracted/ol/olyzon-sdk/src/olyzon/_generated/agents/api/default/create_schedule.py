from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.new_schedule import NewSchedule
from ...models.not_found import NotFound
from ...models.schedule import Schedule
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    *,
    body: NewSchedule,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/conversations/{id}/schedules".format(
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
    Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized | None
):
    if response.status_code == 201:
        response_201 = Schedule.from_dict(response.json())

        return response_201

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
    Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized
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
    body: NewSchedule,
) -> Response[
    Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized
]:
    """Sets a schedule on the conversation, its creator's (an org key cannot:
    its firings act for a person). A conversation holds at most 20 (409).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewSchedule): A schedule to set: its note, and exactly one of `at` (once) or `cron`
            with
            its `timezone` (repeating, at most every 15 minutes).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized]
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
    body: NewSchedule,
) -> (
    Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized | None
):
    """Sets a schedule on the conversation, its creator's (an org key cannot:
    its firings act for a person). A conversation holds at most 20 (409).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewSchedule): A schedule to set: its note, and exactly one of `at` (once) or `cron`
            with
            its `timezone` (repeating, at most every 15 minutes).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized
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
    body: NewSchedule,
) -> Response[
    Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized
]:
    """Sets a schedule on the conversation, its creator's (an org key cannot:
    its firings act for a person). A conversation holds at most 20 (409).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewSchedule): A schedule to set: its note, and exactly one of `at` (once) or `cron`
            with
            its `timezone` (repeating, at most every 15 minutes).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized]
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
    body: NewSchedule,
) -> (
    Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized | None
):
    """Sets a schedule on the conversation, its creator's (an org key cannot:
    its firings act for a person). A conversation holds at most 20 (409).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (NewSchedule): A schedule to set: its note, and exactly one of `at` (once) or `cron`
            with
            its `timezone` (repeating, at most every 15 minutes).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | NotFound | Schedule | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
