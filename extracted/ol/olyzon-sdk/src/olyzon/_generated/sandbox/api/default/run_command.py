from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bash_result import BashResult
from ...models.command_input import CommandInput
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.operation_failed import OperationFailed
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...models.unavailable import Unavailable
from ...types import UNSET, Response


def _get_kwargs(
    session_id: str,
    *,
    body: CommandInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sessions/{session_id}/commands".format(
            session_id=quote(str(session_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    BashResult
    | OperationFailed
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    if response.status_code == 200:

        def _parse_response_200(data: object) -> BashResult | OperationFailed:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = BashResult.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_200_type_1 = OperationFailed.from_dict(data)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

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

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if response.status_code == 503:
        response_503 = Unavailable.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    BashResult
    | OperationFailed
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: CommandInput,
) -> Response[
    BashResult
    | OperationFailed
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """Runs a command with bash in `/mnt`, without network but its egress. Through the
    agents or the campaigns service only, which choose the session: a direct
    call is refused 403. An agent's command is signed in to the platform as the
    person it acts for, until it ends: `@olyzon/sdk`, `olyzon-sdk` (Python) and
    the `olyzon` command need no configuration there.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (CommandInput): Runs a command with bash in `/mnt`, without network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BashResult | OperationFailed | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: CommandInput,
) -> (
    BashResult
    | OperationFailed
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """Runs a command with bash in `/mnt`, without network but its egress. Through the
    agents or the campaigns service only, which choose the session: a direct
    call is refused 403. An agent's command is signed in to the platform as the
    person it acts for, until it ends: `@olyzon/sdk`, `olyzon-sdk` (Python) and
    the `olyzon` command need no configuration there.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (CommandInput): Runs a command with bash in `/mnt`, without network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BashResult | OperationFailed | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable
    """

    return sync_detailed(
        session_id=session_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: CommandInput,
) -> Response[
    BashResult
    | OperationFailed
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
]:
    """Runs a command with bash in `/mnt`, without network but its egress. Through the
    agents or the campaigns service only, which choose the session: a direct
    call is refused 403. An agent's command is signed in to the platform as the
    person it acts for, until it ends: `@olyzon/sdk`, `olyzon-sdk` (Python) and
    the `olyzon` command need no configuration there.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (CommandInput): Runs a command with bash in `/mnt`, without network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BashResult | OperationFailed | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: CommandInput,
) -> (
    BashResult
    | OperationFailed
    | Conflict
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | Unavailable
    | None
):
    """Runs a command with bash in `/mnt`, without network but its egress. Through the
    agents or the campaigns service only, which choose the session: a direct
    call is refused 403. An agent's command is signed in to the platform as the
    person it acts for, until it ends: `@olyzon/sdk`, `olyzon-sdk` (Python) and
    the `olyzon` command need no configuration there.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (CommandInput): Runs a command with bash in `/mnt`, without network.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BashResult | OperationFailed | Conflict | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | Unavailable
    """

    return (
        await asyncio_detailed(
            session_id=session_id,
            client=client,
            body=body,
        )
    ).parsed
