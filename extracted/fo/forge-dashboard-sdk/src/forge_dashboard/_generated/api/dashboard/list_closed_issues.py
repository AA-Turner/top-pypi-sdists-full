from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.closed_issues import ClosedIssues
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
        "url": "/api/v1/issues/closed",
    }


    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Any | ClosedIssues | Error | None:
    if response.status_code == 200:
        response_200 = ClosedIssues.from_dict(response.json())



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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Any | ClosedIssues | Error]:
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

) -> Response[Any | ClosedIssues | Error]:
    """ List the issues closed in the last 90 days

     Every issue the dashboard has read that closed within `windowDays`
    days, from every connected forge, newest close first. Each item keeps
    its own `createdAt` and `closedAt`, so a reader can work out the time
    to close, or count closes on a given day, without another request.
    The page filters the list itself by forge, repository, title, author
    and label, with the fields each item carries.

    Issues of a repository ignored for issues are left out, as are the ones
    the saved issue settings (ignored titles, the Dependency Dashboard)
    hide from the open issues. They're still kept, so they come back once
    the setting changes.

    The list is kept by the server and grows by reading only what closed
    since the last read, so this request never reads a forge. An issue
    that closed again after a reopen carries its latest close. An issue
    that is open again is gone from the list until it closes once more.
    One GitHub says was deleted or transferred is gone too. Forgejo sends
    no delivery for a deleted issue, so one stays until it ages out or the
    server restarts.
    Anything that closed more than `windowDays` days ago is dropped.

    `closeReason` says why an issue closed. GitHub reports `completed` or
    `not_planned`. Forgejo has no such state, so its issues carry
    `unknown`: the forge can't say, and the server doesn't guess. A reader
    that counts issues closed as not planned leaves `unknown` out and says
    so.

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
        Response[Any | ClosedIssues | Error]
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

) -> Any | ClosedIssues | Error | None:
    """ List the issues closed in the last 90 days

     Every issue the dashboard has read that closed within `windowDays`
    days, from every connected forge, newest close first. Each item keeps
    its own `createdAt` and `closedAt`, so a reader can work out the time
    to close, or count closes on a given day, without another request.
    The page filters the list itself by forge, repository, title, author
    and label, with the fields each item carries.

    Issues of a repository ignored for issues are left out, as are the ones
    the saved issue settings (ignored titles, the Dependency Dashboard)
    hide from the open issues. They're still kept, so they come back once
    the setting changes.

    The list is kept by the server and grows by reading only what closed
    since the last read, so this request never reads a forge. An issue
    that closed again after a reopen carries its latest close. An issue
    that is open again is gone from the list until it closes once more.
    One GitHub says was deleted or transferred is gone too. Forgejo sends
    no delivery for a deleted issue, so one stays until it ages out or the
    server restarts.
    Anything that closed more than `windowDays` days ago is dropped.

    `closeReason` says why an issue closed. GitHub reports `completed` or
    `not_planned`. Forgejo has no such state, so its issues carry
    `unknown`: the forge can't say, and the server doesn't guess. A reader
    that counts issues closed as not planned leaves `unknown` out and says
    so.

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
        Any | ClosedIssues | Error
     """


    return sync_detailed(
        client=client,
if_none_match=if_none_match,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    if_none_match: str | Unset = UNSET,

) -> Response[Any | ClosedIssues | Error]:
    """ List the issues closed in the last 90 days

     Every issue the dashboard has read that closed within `windowDays`
    days, from every connected forge, newest close first. Each item keeps
    its own `createdAt` and `closedAt`, so a reader can work out the time
    to close, or count closes on a given day, without another request.
    The page filters the list itself by forge, repository, title, author
    and label, with the fields each item carries.

    Issues of a repository ignored for issues are left out, as are the ones
    the saved issue settings (ignored titles, the Dependency Dashboard)
    hide from the open issues. They're still kept, so they come back once
    the setting changes.

    The list is kept by the server and grows by reading only what closed
    since the last read, so this request never reads a forge. An issue
    that closed again after a reopen carries its latest close. An issue
    that is open again is gone from the list until it closes once more.
    One GitHub says was deleted or transferred is gone too. Forgejo sends
    no delivery for a deleted issue, so one stays until it ages out or the
    server restarts.
    Anything that closed more than `windowDays` days ago is dropped.

    `closeReason` says why an issue closed. GitHub reports `completed` or
    `not_planned`. Forgejo has no such state, so its issues carry
    `unknown`: the forge can't say, and the server doesn't guess. A reader
    that counts issues closed as not planned leaves `unknown` out and says
    so.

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
        Response[Any | ClosedIssues | Error]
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

) -> Any | ClosedIssues | Error | None:
    """ List the issues closed in the last 90 days

     Every issue the dashboard has read that closed within `windowDays`
    days, from every connected forge, newest close first. Each item keeps
    its own `createdAt` and `closedAt`, so a reader can work out the time
    to close, or count closes on a given day, without another request.
    The page filters the list itself by forge, repository, title, author
    and label, with the fields each item carries.

    Issues of a repository ignored for issues are left out, as are the ones
    the saved issue settings (ignored titles, the Dependency Dashboard)
    hide from the open issues. They're still kept, so they come back once
    the setting changes.

    The list is kept by the server and grows by reading only what closed
    since the last read, so this request never reads a forge. An issue
    that closed again after a reopen carries its latest close. An issue
    that is open again is gone from the list until it closes once more.
    One GitHub says was deleted or transferred is gone too. Forgejo sends
    no delivery for a deleted issue, so one stays until it ages out or the
    server restarts.
    Anything that closed more than `windowDays` days ago is dropped.

    `closeReason` says why an issue closed. GitHub reports `completed` or
    `not_planned`. Forgejo has no such state, so its issues carry
    `unknown`: the forge can't say, and the server doesn't guess. A reader
    that counts issues closed as not planned leaves `unknown` out and says
    so.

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
        Any | ClosedIssues | Error
     """


    return (await asyncio_detailed(
        client=client,
if_none_match=if_none_match,

    )).parsed
