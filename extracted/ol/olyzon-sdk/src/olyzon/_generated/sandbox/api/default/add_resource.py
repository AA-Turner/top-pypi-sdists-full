from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.resource import Resource
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    session_id: str,
    *,
    body: Resource,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sessions/{session_id}/resources".format(
            session_id=quote(str(session_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: Resource,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Adds a resource to the session, or changes how it holds it: every
    operation after it holds its folder. For the agents service alone, which
    checks the person's rights on the resource first (`service-agents.cedar`;
    a direct call is refused 403). 404 unless its top-level folder is
    provisioned: `root`, the workspace's, once its host is recorded, or a
    member's (`user_…`, `MemberProvisioning`). The folder itself is not
    checked here: an operation answers `resource_not_found` while it does
    not exist. `packages`, once the host is recorded, is the packages installed
    for the workspace's campaigns, which only the campaigns service holds for
    writing.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (Resource): A resource the session holds: its folder, at `/mnt/<path>` in the jail.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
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
    body: Resource,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Adds a resource to the session, or changes how it holds it: every
    operation after it holds its folder. For the agents service alone, which
    checks the person's rights on the resource first (`service-agents.cedar`;
    a direct call is refused 403). 404 unless its top-level folder is
    provisioned: `root`, the workspace's, once its host is recorded, or a
    member's (`user_…`, `MemberProvisioning`). The folder itself is not
    checked here: an operation answers `resource_not_found` while it does
    not exist. `packages`, once the host is recorded, is the packages installed
    for the workspace's campaigns, which only the campaigns service holds for
    writing.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (Resource): A resource the session holds: its folder, at `/mnt/<path>` in the jail.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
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
    body: Resource,
) -> Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Adds a resource to the session, or changes how it holds it: every
    operation after it holds its folder. For the agents service alone, which
    checks the person's rights on the resource first (`service-agents.cedar`;
    a direct call is refused 403). 404 unless its top-level folder is
    provisioned: `root`, the workspace's, once its host is recorded, or a
    member's (`user_…`, `MemberProvisioning`). The folder itself is not
    checked here: an operation answers `resource_not_found` while it does
    not exist. `packages`, once the host is recorded, is the packages installed
    for the workspace's campaigns, which only the campaigns service holds for
    writing.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (Resource): A resource the session holds: its folder, at `/mnt/<path>` in the jail.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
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
    body: Resource,
) -> Any | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Adds a resource to the session, or changes how it holds it: every
    operation after it holds its folder. For the agents service alone, which
    checks the person's rights on the resource first (`service-agents.cedar`;
    a direct call is refused 403). 404 unless its top-level folder is
    provisioned: `root`, the workspace's, once its host is recorded, or a
    member's (`user_…`, `MemberProvisioning`). The folder itself is not
    checked here: an operation answers `resource_not_found` while it does
    not exist. `packages`, once the host is recorded, is the packages installed
    for the workspace's campaigns, which only the campaigns service holds for
    writing.

    Args:
        session_id (str): A session's ID, as its caller gives it (a worker's, its job's): 33
            characters at least.
        body (Resource): A resource the session holds: its folder, at `/mnt/<path>` in the jail.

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
            body=body,
        )
    ).parsed
