from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_field import GitHubProjectField
from ...models.git_hub_project_wip_limit import GitHubProjectWipLimit
from ...types import Response


def _get_kwargs(
    link_id: UUID,
    field_id: UUID,
    *,
    body: GitHubProjectWipLimit,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/board-github/links/{link_id}/fields/{field_id}/wip".format(
            link_id=quote(str(link_id), safe=""),
            field_id=quote(str(field_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectField | None:
    if response.status_code == 200:
        response_200 = GitHubProjectField.from_dict(response.json())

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
) -> Response[Error | GitHubProjectField]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    link_id: UUID,
    field_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectWipLimit,
) -> Response[Error | GitHubProjectField]:
    """Set an advisory WIP limit on one status option.

     **GitHub has no WIP limit feature at all**, so this is new capability rather than a nicer rendering
    of theirs. It writes nothing to GitHub and cannot fail because of them.

    Advisory, exactly as a board column's limit is: a limit that *refused* a move would turn a
    management convention into an outage at 17:55 on a Friday — and here it would be refusing a write
    into somebody else's GitHub. `limit: null` clears it.

    Args:
        link_id (UUID):
        field_id (UUID):
        body (GitHubProjectWipLimit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectField]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        field_id=field_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    field_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectWipLimit,
) -> Error | GitHubProjectField | None:
    """Set an advisory WIP limit on one status option.

     **GitHub has no WIP limit feature at all**, so this is new capability rather than a nicer rendering
    of theirs. It writes nothing to GitHub and cannot fail because of them.

    Advisory, exactly as a board column's limit is: a limit that *refused* a move would turn a
    management convention into an outage at 17:55 on a Friday — and here it would be refusing a write
    into somebody else's GitHub. `limit: null` clears it.

    Args:
        link_id (UUID):
        field_id (UUID):
        body (GitHubProjectWipLimit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectField
    """

    return sync_detailed(
        link_id=link_id,
        field_id=field_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    field_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectWipLimit,
) -> Response[Error | GitHubProjectField]:
    """Set an advisory WIP limit on one status option.

     **GitHub has no WIP limit feature at all**, so this is new capability rather than a nicer rendering
    of theirs. It writes nothing to GitHub and cannot fail because of them.

    Advisory, exactly as a board column's limit is: a limit that *refused* a move would turn a
    management convention into an outage at 17:55 on a Friday — and here it would be refusing a write
    into somebody else's GitHub. `limit: null` clears it.

    Args:
        link_id (UUID):
        field_id (UUID):
        body (GitHubProjectWipLimit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectField]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
        field_id=field_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    field_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: GitHubProjectWipLimit,
) -> Error | GitHubProjectField | None:
    """Set an advisory WIP limit on one status option.

     **GitHub has no WIP limit feature at all**, so this is new capability rather than a nicer rendering
    of theirs. It writes nothing to GitHub and cannot fail because of them.

    Advisory, exactly as a board column's limit is: a limit that *refused* a move would turn a
    management convention into an outage at 17:55 on a Friday — and here it would be refusing a write
    into somebody else's GitHub. `limit: null` clears it.

    Args:
        link_id (UUID):
        field_id (UUID):
        body (GitHubProjectWipLimit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectField
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            field_id=field_id,
            client=client,
            body=body,
        )
    ).parsed
