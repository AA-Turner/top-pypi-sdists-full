from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.git_hub_project_roadmap import GitHubProjectRoadmap
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/board-github/roadmap",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GitHubProjectRoadmap | None:
    if response.status_code == 200:
        response_200 = GitHubProjectRoadmap.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GitHubProjectRoadmap]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GitHubProjectRoadmap]:
    """A dated timeline across every linked GitHub Project.

     Built from whichever DATE and ITERATION fields each project actually has. Lanes are the iteration
    where a project has one and the project where it does not, so one timeline stays readable across a
    sprint-driven engineering project and a date-driven client project at once. GitHub's own roadmap
    layout can do neither — it is per-project and cannot see our board cards.

    Items with no date are **omitted and counted** in `items_without_dates`, never given an invented
    date: a chart of our guesses would be worse than a gap.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectRoadmap]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | GitHubProjectRoadmap | None:
    """A dated timeline across every linked GitHub Project.

     Built from whichever DATE and ITERATION fields each project actually has. Lanes are the iteration
    where a project has one and the project where it does not, so one timeline stays readable across a
    sprint-driven engineering project and a date-driven client project at once. GitHub's own roadmap
    layout can do neither — it is per-project and cannot see our board cards.

    Items with no date are **omitted and counted** in `items_without_dates`, never given an invented
    date: a chart of our guesses would be worse than a gap.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectRoadmap
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GitHubProjectRoadmap]:
    """A dated timeline across every linked GitHub Project.

     Built from whichever DATE and ITERATION fields each project actually has. Lanes are the iteration
    where a project has one and the project where it does not, so one timeline stays readable across a
    sprint-driven engineering project and a date-driven client project at once. GitHub's own roadmap
    layout can do neither — it is per-project and cannot see our board cards.

    Items with no date are **omitted and counted** in `items_without_dates`, never given an invented
    date: a chart of our guesses would be worse than a gap.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GitHubProjectRoadmap]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | GitHubProjectRoadmap | None:
    """A dated timeline across every linked GitHub Project.

     Built from whichever DATE and ITERATION fields each project actually has. Lanes are the iteration
    where a project has one and the project where it does not, so one timeline stays readable across a
    sprint-driven engineering project and a date-driven client project at once. GitHub's own roadmap
    layout can do neither — it is per-project and cannot see our board cards.

    Items with no date are **omitted and counted** in `items_without_dates`, never given an invented
    date: a chart of our guesses would be worse than a gap.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GitHubProjectRoadmap
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
