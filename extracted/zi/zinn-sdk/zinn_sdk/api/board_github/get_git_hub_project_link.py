from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_link_detail import GitHubProjectLinkDetail
from ...types import Response


def _get_kwargs(
    link_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/board-github/links/{link_id}".format(
            link_id=quote(str(link_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectLinkDetail | None:
    if response.status_code == 200:
        response_200 = GitHubProjectLinkDetail.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GitHubProjectLinkDetail]:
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
) -> Response[Error | GitHubProjectLinkDetail]:
    """One connection, with its WIP report and its open notices.

     The connection screen's whole payload in one call: the project, its fields with their options, the
    per-status counts against any WIP limits, and the notices GitHub does not raise — overdue items,
    items nothing has touched for a fortnight, and columns over their limit. `last_synced_at` and
    `last_attempted_at` are both returned and are different questions: a connection GitHub keeps
    refusing has a recent attempt and a stale success, and reporting only the first would show a healthy
    timestamp on a connection that has been broken for a week.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLinkDetail]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GitHubProjectLinkDetail | None:
    """One connection, with its WIP report and its open notices.

     The connection screen's whole payload in one call: the project, its fields with their options, the
    per-status counts against any WIP limits, and the notices GitHub does not raise — overdue items,
    items nothing has touched for a fortnight, and columns over their limit. `last_synced_at` and
    `last_attempted_at` are both returned and are different questions: a connection GitHub keeps
    refusing has a recent attempt and a stale success, and reporting only the first would show a healthy
    timestamp on a connection that has been broken for a week.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLinkDetail
    """

    return sync_detailed(
        link_id=link_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GitHubProjectLinkDetail]:
    """One connection, with its WIP report and its open notices.

     The connection screen's whole payload in one call: the project, its fields with their options, the
    per-status counts against any WIP limits, and the notices GitHub does not raise — overdue items,
    items nothing has touched for a fortnight, and columns over their limit. `last_synced_at` and
    `last_attempted_at` are both returned and are different questions: a connection GitHub keeps
    refusing has a recent attempt and a stale success, and reporting only the first would show a healthy
    timestamp on a connection that has been broken for a week.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectLinkDetail]
    """

    kwargs = _get_kwargs(
        link_id=link_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    link_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GitHubProjectLinkDetail | None:
    """One connection, with its WIP report and its open notices.

     The connection screen's whole payload in one call: the project, its fields with their options, the
    per-status counts against any WIP limits, and the notices GitHub does not raise — overdue items,
    items nothing has touched for a fortnight, and columns over their limit. `last_synced_at` and
    `last_attempted_at` are both returned and are different questions: a connection GitHub keeps
    refusing has a recent attempt and a stale success, and reporting only the first would show a healthy
    timestamp on a connection that has been broken for a week.

    Args:
        link_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectLinkDetail
    """

    return (
        await asyncio_detailed(
            link_id=link_id,
            client=client,
        )
    ).parsed
