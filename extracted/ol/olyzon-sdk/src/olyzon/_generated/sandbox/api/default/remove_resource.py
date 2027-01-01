from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    session_id: str,
    *,
    path: str,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["path"] = path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sessions/{session_id}/resources".format(
            session_id=quote(str(session_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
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
    path: str,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Removes a resource from the session: no operation after it holds its
    folder. For the agents service alone, as `addResource`. Answered 204
    whether the session held it or not.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A resource's folder, relative to the workspace's: plain names separated by
            `/`, in the workspace's own folder (`root/campaigns/c1`) or in a member's
            (`user_…/campaigns/c7`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        path=path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Removes a resource from the session: no operation after it holds its
    folder. For the agents service alone, as `addResource`. Answered 204
    whether the session held it or not.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A resource's folder, relative to the workspace's: plain names separated by
            `/`, in the workspace's own folder (`root/campaigns/c1`) or in a member's
            (`user_…/campaigns/c7`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        session_id=session_id,
        client=client,
        path=path,
    ).parsed


async def asyncio_detailed(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Removes a resource from the session: no operation after it holds its
    folder. For the agents service alone, as `addResource`. Answered 204
    whether the session held it or not.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A resource's folder, relative to the workspace's: plain names separated by
            `/`, in the workspace's own folder (`root/campaigns/c1`) or in a member's
            (`user_…/campaigns/c7`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        session_id=session_id,
        path=path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    session_id: str,
    *,
    client: AuthenticatedClient | Client,
    path: str,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Removes a resource from the session: no operation after it holds its
    folder. For the agents service alone, as `addResource`. Answered 204
    whether the session held it or not.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        path (str): A resource's folder, relative to the workspace's: plain names separated by
            `/`, in the workspace's own folder (`root/campaigns/c1`) or in a member's
            (`user_…/campaigns/c7`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            session_id=session_id,
            client=client,
            path=path,
        )
    ).parsed
