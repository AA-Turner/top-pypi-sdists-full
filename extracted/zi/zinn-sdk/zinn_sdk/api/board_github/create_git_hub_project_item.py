from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_item import GitHubProjectItem
from ...models.git_hub_project_item_create import GitHubProjectItemCreate
from ...types import Response


def _get_kwargs(
    link_id: UUID,
    *,
    body: GitHubProjectItemCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/board-github/links/{link_id}/items".format(
            link_id=quote(str(link_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectItem | None:
    if response.status_code == 201:
        response_201 = GitHubProjectItem.from_dict(response.json())

        return response_201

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
) -> Response[Error | GitHubProjectItem]:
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
    body: GitHubProjectItemCreate,
) -> Response[Error | GitHubProjectItem]:
    """Post a new item to the GitHub Project from our UI.

     Creates a draft item on GitHub and sets whatever field values were sent, then **reads the item back
    from GitHub** rather than assembling the response from our own input. A mutation's echo is our own
    payload handed back, so building the row from it would make the row agree with our intention whether
    or not GitHub stored it.

    A field whose type GitHub's field-value mutation cannot set is skipped rather than refused, and the
    read-back is what tells the truth about which values landed.

    Args:
        link_id (UUID):
        body (GitHubProjectItemCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectItem]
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
    body: GitHubProjectItemCreate,
) -> Error | GitHubProjectItem | None:
    """Post a new item to the GitHub Project from our UI.

     Creates a draft item on GitHub and sets whatever field values were sent, then **reads the item back
    from GitHub** rather than assembling the response from our own input. A mutation's echo is our own
    payload handed back, so building the row from it would make the row agree with our intention whether
    or not GitHub stored it.

    A field whose type GitHub's field-value mutation cannot set is skipped rather than refused, and the
    read-back is what tells the truth about which values landed.

    Args:
        link_id (UUID):
        body (GitHubProjectItemCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectItem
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
    body: GitHubProjectItemCreate,
) -> Response[Error | GitHubProjectItem]:
    """Post a new item to the GitHub Project from our UI.

     Creates a draft item on GitHub and sets whatever field values were sent, then **reads the item back
    from GitHub** rather than assembling the response from our own input. A mutation's echo is our own
    payload handed back, so building the row from it would make the row agree with our intention whether
    or not GitHub stored it.

    A field whose type GitHub's field-value mutation cannot set is skipped rather than refused, and the
    read-back is what tells the truth about which values landed.

    Args:
        link_id (UUID):
        body (GitHubProjectItemCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectItem]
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
    body: GitHubProjectItemCreate,
) -> Error | GitHubProjectItem | None:
    """Post a new item to the GitHub Project from our UI.

     Creates a draft item on GitHub and sets whatever field values were sent, then **reads the item back
    from GitHub** rather than assembling the response from our own input. A mutation's echo is our own
    payload handed back, so building the row from it would make the row agree with our intention whether
    or not GitHub stored it.

    A field whose type GitHub's field-value mutation cannot set is skipped rather than refused, and the
    read-back is what tells the truth about which values landed.

    Args:
        link_id (UUID):
        body (GitHubProjectItemCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectItem
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
            body=body,
        )
    ).parsed
