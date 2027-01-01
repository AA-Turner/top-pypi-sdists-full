from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.closed_pull_requests import ClosedPullRequests
from ...models.error import Error
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    if_none_match: str | Unset = UNSET,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = if_none_match



    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/pull-requests/closed",
    }


    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | ClosedPullRequests | Error | None:
    if response.status_code == 200:
        response_200 = ClosedPullRequests.from_dict(response.json())



        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Any | ClosedPullRequests | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    if_none_match: str | Unset = UNSET,

) -> Response[Any | ClosedPullRequests | Error]:
    """ List the pull requests closed in the last 90 days

     Every pull request the dashboard has read that was merged or closed
    within `windowDays` days, from every connected forge, newest close
    first. Bot and release pull requests are included. Each item keeps its
    own `createdAt`, `closedAt` and `mergedAt`, so a reader can work out
    the time to merge, or count merges on a given day, without another
    request.

    The list is kept by the server. It grows from `closed` webhook
    deliveries, and by reading only what changed since the last read, so
    this request never reads a forge. One that is open again is gone from
    the list until it closes once more. Forgejo sends no delivery for a
    deleted pull request, so one stays until it ages out or the server
    restarts. Anything that closed more than
    `windowDays` days ago is dropped. A repository ignored for pull
    requests, or no longer listed by the dashboard, is left out.

    `filling` is true while a forge's first read of the window is still
    running, so a list that looks short is not mistaken for a quiet period.

    The list can be long, so the reply carries an `ETag`. Send it back as
    `If-None-Match` and an unchanged list answers 304 with no body.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ClosedPullRequests | Error]
     """


    kwargs = _get_kwargs(
        if_none_match=if_none_match,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    if_none_match: str | Unset = UNSET,

) -> Any | ClosedPullRequests | Error | None:
    """ List the pull requests closed in the last 90 days

     Every pull request the dashboard has read that was merged or closed
    within `windowDays` days, from every connected forge, newest close
    first. Bot and release pull requests are included. Each item keeps its
    own `createdAt`, `closedAt` and `mergedAt`, so a reader can work out
    the time to merge, or count merges on a given day, without another
    request.

    The list is kept by the server. It grows from `closed` webhook
    deliveries, and by reading only what changed since the last read, so
    this request never reads a forge. One that is open again is gone from
    the list until it closes once more. Forgejo sends no delivery for a
    deleted pull request, so one stays until it ages out or the server
    restarts. Anything that closed more than
    `windowDays` days ago is dropped. A repository ignored for pull
    requests, or no longer listed by the dashboard, is left out.

    `filling` is true while a forge's first read of the window is still
    running, so a list that looks short is not mistaken for a quiet period.

    The list can be long, so the reply carries an `ETag`. Send it back as
    `If-None-Match` and an unchanged list answers 304 with no body.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ClosedPullRequests | Error
     """


    return sync_detailed(
        client=client,
if_none_match=if_none_match,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    if_none_match: str | Unset = UNSET,

) -> Response[Any | ClosedPullRequests | Error]:
    """ List the pull requests closed in the last 90 days

     Every pull request the dashboard has read that was merged or closed
    within `windowDays` days, from every connected forge, newest close
    first. Bot and release pull requests are included. Each item keeps its
    own `createdAt`, `closedAt` and `mergedAt`, so a reader can work out
    the time to merge, or count merges on a given day, without another
    request.

    The list is kept by the server. It grows from `closed` webhook
    deliveries, and by reading only what changed since the last read, so
    this request never reads a forge. One that is open again is gone from
    the list until it closes once more. Forgejo sends no delivery for a
    deleted pull request, so one stays until it ages out or the server
    restarts. Anything that closed more than
    `windowDays` days ago is dropped. A repository ignored for pull
    requests, or no longer listed by the dashboard, is left out.

    `filling` is true while a forge's first read of the window is still
    running, so a list that looks short is not mistaken for a quiet period.

    The list can be long, so the reply carries an `ETag`. Send it back as
    `If-None-Match` and an unchanged list answers 304 with no body.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ClosedPullRequests | Error]
     """


    kwargs = _get_kwargs(
        if_none_match=if_none_match,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    if_none_match: str | Unset = UNSET,

) -> Any | ClosedPullRequests | Error | None:
    """ List the pull requests closed in the last 90 days

     Every pull request the dashboard has read that was merged or closed
    within `windowDays` days, from every connected forge, newest close
    first. Bot and release pull requests are included. Each item keeps its
    own `createdAt`, `closedAt` and `mergedAt`, so a reader can work out
    the time to merge, or count merges on a given day, without another
    request.

    The list is kept by the server. It grows from `closed` webhook
    deliveries, and by reading only what changed since the last read, so
    this request never reads a forge. One that is open again is gone from
    the list until it closes once more. Forgejo sends no delivery for a
    deleted pull request, so one stays until it ages out or the server
    restarts. Anything that closed more than
    `windowDays` days ago is dropped. A repository ignored for pull
    requests, or no longer listed by the dashboard, is left out.

    `filling` is true while a forge's first read of the window is still
    running, so a list that looks short is not mistaken for a quiet period.

    The list can be long, so the reply carries an `ETag`. Send it back as
    `If-None-Match` and an unchanged list answers 304 with no body.

    Args:
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ClosedPullRequests | Error
     """


    return (await asyncio_detailed(
        client=client,
if_none_match=if_none_match,

    )).parsed
