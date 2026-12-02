from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_link import GitHubProjectLink
from ...models.git_hub_project_link_update import GitHubProjectLinkUpdate
from ...types import Response


def _get_kwargs(
    link_id: UUID,
    *,
    body: GitHubProjectLinkUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/board-github/links/{link_id}".format(
            link_id=quote(str(link_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectLink | None:
    if response.status_code == 200:
        response_200 = GitHubProjectLink.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GitHubProjectLink]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectLinkUpdate,
) -> Response[Error | GitHubProjectLink]:
    """Change a connection's sync direction or the board it sits alongside.

     `direction` moves a connection between two-way and read-only. A new connection is two-way
    immediately; read-only exists for a customer who wants a mirror they cannot break, and it is the
    honest remedy when GitHub keeps refusing our writes — turning writes off is better than a screen
    that accepts edits which never arrive.

    Args:
        link_id (UUID):
        body (GitHubProjectLinkUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLink]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectLinkUpdate,
) -> Error | GitHubProjectLink | None:
    """Change a connection's sync direction or the board it sits alongside.

     `direction` moves a connection between two-way and read-only. A new connection is two-way
    immediately; read-only exists for a customer who wants a mirror they cannot break, and it is the
    honest remedy when GitHub keeps refusing our writes — turning writes off is better than a screen
    that accepts edits which never arrive.

    Args:
        link_id (UUID):
        body (GitHubProjectLinkUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLink
    """

    return sync_detailed(
        link_id=link_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectLinkUpdate,
) -> Response[Error | GitHubProjectLink]:
    """Change a connection's sync direction or the board it sits alongside.

     `direction` moves a connection between two-way and read-only. A new connection is two-way
    immediately; read-only exists for a customer who wants a mirror they cannot break, and it is the
    honest remedy when GitHub keeps refusing our writes — turning writes off is better than a screen
    that accepts edits which never arrive.

    Args:
        link_id (UUID):
        body (GitHubProjectLinkUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLink]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectLinkUpdate,
) -> Error | GitHubProjectLink | None:
    """Change a connection's sync direction or the board it sits alongside.

     `direction` moves a connection between two-way and read-only. A new connection is two-way
    immediately; read-only exists for a customer who wants a mirror they cannot break, and it is the
    honest remedy when GitHub keeps refusing our writes — turning writes off is better than a screen
    that accepts edits which never arrive.

    Args:
        link_id (UUID):
        body (GitHubProjectLinkUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLink
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
            body=body,
        )
    ).parsed
