from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_project_page import TimeProjectPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    client_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_client_id: str | Unset = UNSET
    if not isinstance(client_id, Unset):
        json_client_id = str(client_id)
    params["client_id"] = json_client_id

    params["include_archived"] = include_archived

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency/time/projects",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TimeProjectPage | None:
    if response.status_code == 200:
        response_200 = TimeProjectPage.from_dict(response.json())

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
) -> Response[Error | TimeProjectPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeProjectPage]:
    """The agency's time-tracking projects.

     Bodies of work an agency logs time against. A project with no `client_id` is **internal** work —
    reported on, never invoiced — which an agency needs or the timesheet stops being a record of where
    the week went.

    Args:
        client_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeProjectPage]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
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
    client_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeProjectPage | None:
    """The agency's time-tracking projects.

     Bodies of work an agency logs time against. A project with no `client_id` is **internal** work —
    reported on, never invoiced — which an agency needs or the timesheet stops being a record of where
    the week went.

    Args:
        client_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeProjectPage
    """

    return sync_detailed(
        client=client,
        client_id=client_id,
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | TimeProjectPage]:
    """The agency's time-tracking projects.

     Bodies of work an agency logs time against. A project with no `client_id` is **internal** work —
    reported on, never invoiced — which an agency needs or the timesheet stops being a record of where
    the week went.

    Args:
        client_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeProjectPage]
    """

    kwargs = _get_kwargs(
        client_id=client_id,
        include_archived=include_archived,
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    client_id: UUID | Unset = UNSET,
    include_archived: bool | Unset = False,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | TimeProjectPage | None:
    """The agency's time-tracking projects.

     Bodies of work an agency logs time against. A project with no `client_id` is **internal** work —
    reported on, never invoiced — which an agency needs or the timesheet stops being a record of where
    the week went.

    Args:
        client_id (UUID | Unset):
        include_archived (bool | Unset):  Default: False.
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeProjectPage
    """

    return (
        await asyncio_detailed(
            client=client,
            client_id=client_id,
            include_archived=include_archived,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
