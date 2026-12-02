from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_task_page import TimeTaskPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    project_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_project_id: str | Unset = UNSET
    if not isinstance(project_id, Unset):
        json_project_id = str(project_id)
    params["project_id"] = json_project_id

    params["include_archived"] = include_archived

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/time/tasks",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeTaskPage | None:
    if response.status_code == 200:
        response_200 = TimeTaskPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TimeTaskPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    project_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeTaskPage]:
    """The named pieces of work inside a project.

     A task is the finest thing a rate can be set on — the owner's *"a per hour rate for each thing"*.
    `fixed_price_billed` says whether a fixed-price task has already been invoiced, so the screen can
    say "already billed" rather than showing it as free work.

    Args:
        project_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeTaskPage]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    project_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeTaskPage | None:
    """The named pieces of work inside a project.

     A task is the finest thing a rate can be set on — the owner's *"a per hour rate for each thing"*.
    `fixed_price_billed` says whether a fixed-price task has already been invoiced, so the screen can
    say "already billed" rather than showing it as free work.

    Args:
        project_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeTaskPage
    """

    return sync_detailed(
        client=client,
        project_id=project_id,
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    project_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeTaskPage]:
    """The named pieces of work inside a project.

     A task is the finest thing a rate can be set on — the owner's *"a per hour rate for each thing"*.
    `fixed_price_billed` says whether a fixed-price task has already been invoiced, so the screen can
    say "already billed" rather than showing it as free work.

    Args:
        project_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeTaskPage]
    """

    kwargs = _get_kwargs(
        project_id=project_id,
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    project_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeTaskPage | None:
    """The named pieces of work inside a project.

     A task is the finest thing a rate can be set on — the owner's *"a per hour rate for each thing"*.
    `fixed_price_billed` says whether a fixed-price task has already been invoiced, so the screen can
    say "already billed" rather than showing it as free work.

    Args:
        project_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeTaskPage
    """

    return (
        await asyncio_detailed(
            client=client,
            project_id=project_id,
            include_archived=include_archived,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
