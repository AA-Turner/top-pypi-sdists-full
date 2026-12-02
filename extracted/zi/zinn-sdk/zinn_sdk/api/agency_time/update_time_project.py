from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_project import TimeProject
from ...models.time_project_update import TimeProjectUpdate
from ...types import Response


def _get_kwargs(
    project_id: UUID,
    *,
    body: TimeProjectUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/agency/time/projects/{project_id}".format(
            project_id=quote(str(project_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeProject | None:
    if response.status_code == 200:
        response_200 = TimeProject.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TimeProject]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeProjectUpdate,
) -> Response[Error | TimeProject]:
    """Rename, re-assign or archive a project.

     ⛔ Archiving hides a project from the pickers; it never deletes it. Time already logged against it
    stays on the timesheet and on any invoice it reached, because a project is part of how that money
    was arrived at.

    Changing `client_id` re-points FUTURE work only — an entry denormalises its client at creation, so
    hours already logged stay attributed to the client they were done for.

    Args:
        project_id (UUID):
        body (TimeProjectUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeProject]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeProjectUpdate,
) -> Error | TimeProject | None:
    """Rename, re-assign or archive a project.

     ⛔ Archiving hides a project from the pickers; it never deletes it. Time already logged against it
    stays on the timesheet and on any invoice it reached, because a project is part of how that money
    was arrived at.

    Changing `client_id` re-points FUTURE work only — an entry denormalises its client at creation, so
    hours already logged stay attributed to the client they were done for.

    Args:
        project_id (UUID):
        body (TimeProjectUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeProject
    """

    return sync_detailed(
        project_id=project_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeProjectUpdate,
) -> Response[Error | TimeProject]:
    """Rename, re-assign or archive a project.

     ⛔ Archiving hides a project from the pickers; it never deletes it. Time already logged against it
    stays on the timesheet and on any invoice it reached, because a project is part of how that money
    was arrived at.

    Changing `client_id` re-points FUTURE work only — an entry denormalises its client at creation, so
    hours already logged stay attributed to the client they were done for.

    Args:
        project_id (UUID):
        body (TimeProjectUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeProject]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    project_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TimeProjectUpdate,
) -> Error | TimeProject | None:
    """Rename, re-assign or archive a project.

     ⛔ Archiving hides a project from the pickers; it never deletes it. Time already logged against it
    stays on the timesheet and on any invoice it reached, because a project is part of how that money
    was arrived at.

    Changing `client_id` re-points FUTURE work only — an entry denormalises its client at creation, so
    hours already logged stay attributed to the client they were done for.

    Args:
        project_id (UUID):
        body (TimeProjectUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeProject
    """

    return (
        await asyncio_detailed(
            project_id=project_id,
            client=client,
            body=body,
        )
    ).parsed
