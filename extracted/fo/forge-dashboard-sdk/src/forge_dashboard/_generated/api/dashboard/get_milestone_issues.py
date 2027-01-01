from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.get_milestone_issues_state import GetMilestoneIssuesState
from ...models.milestone_issues import MilestoneIssues
from ...models.rate_limited_error import RateLimitedError
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    forge: Forge,
    owner: str,
    repo: str,
    number: int,
    *,
    cursor: str | Unset = UNSET,
    state: GetMilestoneIssuesState | Unset = GetMilestoneIssuesState.ALL,
    limit: int | Unset = 30,
    cached: bool | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["limit"] = limit

    params["cached"] = cached


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/milestones/{forge}/{owner}/{repo}/{number}/issues".format(forge=quote(str(forge), safe=""),owner=quote(str(owner), safe=""),repo=quote(str(repo), safe=""),number=quote(str(number), safe=""),),
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | MilestoneIssues | RateLimitedError | None:
    if response.status_code == 200:
        response_200 = MilestoneIssues.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())



        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())



        return response_404

    if response.status_code == 429:
        response_429 = RateLimitedError.from_dict(response.json())



        return response_429

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())



        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | MilestoneIssues | RateLimitedError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    forge: Forge,
    owner: str,
    repo: str,
    number: int,
    *,
    client: AuthenticatedClient,
    cursor: str | Unset = UNSET,
    state: GetMilestoneIssuesState | Unset = GetMilestoneIssuesState.ALL,
    limit: int | Unset = 30,
    cached: bool | Unset = UNSET,

) -> Response[Error | MilestoneIssues | RateLimitedError]:
    """ Read one milestone's issues, open and closed, on demand

     What the milestone dialog lists: the issues in one milestone of one
    repository, open and closed, as the Issues overview draws a row. The
    read happens only when a dialog opens. The closed issues are never
    part of GET /api/v1/dashboard's snapshot or its stream.

    A milestone belongs to one repository, so this answers for one
    repository. A page that merges same-named milestones from several
    repositories makes one call per repository and merges the answers
    itself. `limit`, `cursor`, `nextCursor` and `moreUrl` are all per
    repository, one call each.

    The answer is saved with the other details. Reading follows
    GET /api/v1/issues/details: `cached=true` answers with the saved read
    or a 404, and a 429 or 502 from the forge answers 200 with the saved
    read and `stale` set. Without a saved read those are errors. A
    `cached=true` answer may carry `current`, which says the live read can
    be skipped (see `MilestoneIssues.current`).

    Where `cached=true` finds nothing saved, a first-page read of `open` or
    `all` issues of a milestone the dashboard holds an open issue of is not
    a 404: it answers 200 from those open issues, newest first, with
    `complete` false and `closedCount` null. The client draws it and then
    asks again without `cached`. Closed issues, a `cursor` and a milestone
    with no open issue stay the 404.

    `state` picks which issues are listed: `open`, `closed` or `all`
    (the default). A dialog that shows an Open group and then a Closed
    group asks for each with its own `state`, and keeps one cursor for
    each. Items are ordered by issue number, newest first, within any
    `state`. On GitHub a cursor marks an issue, so it stays valid while
    issues close. On Forgejo it marks a page number, so an issue that
    changes state between two pages can be skipped or listed twice. A
    page holds at most `limit` issues. When more remain, `nextCursor` is the cursor for
    the next page and `moreUrl` is the milestone's issue list on the
    forge. `moreUrl` is null when nothing is cut off, which is when
    `nextCursor` is null. A cursor that lands past the last issue,
    because issues closed while a client was paging, answers 200 with
    empty `items` and a null `nextCursor`, and is not saved.

    Each item is the Issues overview row (see `MilestoneIssue`) with its
    `state`, `closedAt` and `closedBy`. The pull requests that link to an
    issue are not repeated in each item. They come from the pull requests
    the dashboard already holds, so a read costs the forge no request for
    them, and they are the open ones only: a pull request that merged or
    closed is not in `linked`, and has no CI. An item's `linked` names
    each by a key into the top-level `pullRequests` map, which holds each
    pull request's CI and checks once, with the relation to that issue.
    The relations are the ones the overview row uses.

    `openCount`, `closedCount` and `items` are for this repository's
    milestone only, so a page that merges same-named milestones from
    several repositories adds them up itself. The two counts cover the
    whole milestone whatever `state` is asked for, so they don't change
    from one page or `state` to the next. They count issues only, pull
    requests left out, and so do `Milestone.openCount` and
    `Milestone.closedCount` everywhere else. The chip and this list agree.

    Args:
        forge (Forge):
        owner (str):
        repo (str):
        number (int):
        cursor (str | Unset):
        state (GetMilestoneIssuesState | Unset):  Default: GetMilestoneIssuesState.ALL.
        limit (int | Unset):  Default: 30.
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MilestoneIssues | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
owner=owner,
repo=repo,
number=number,
cursor=cursor,
state=state,
limit=limit,
cached=cached,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    forge: Forge,
    owner: str,
    repo: str,
    number: int,
    *,
    client: AuthenticatedClient,
    cursor: str | Unset = UNSET,
    state: GetMilestoneIssuesState | Unset = GetMilestoneIssuesState.ALL,
    limit: int | Unset = 30,
    cached: bool | Unset = UNSET,

) -> Error | MilestoneIssues | RateLimitedError | None:
    """ Read one milestone's issues, open and closed, on demand

     What the milestone dialog lists: the issues in one milestone of one
    repository, open and closed, as the Issues overview draws a row. The
    read happens only when a dialog opens. The closed issues are never
    part of GET /api/v1/dashboard's snapshot or its stream.

    A milestone belongs to one repository, so this answers for one
    repository. A page that merges same-named milestones from several
    repositories makes one call per repository and merges the answers
    itself. `limit`, `cursor`, `nextCursor` and `moreUrl` are all per
    repository, one call each.

    The answer is saved with the other details. Reading follows
    GET /api/v1/issues/details: `cached=true` answers with the saved read
    or a 404, and a 429 or 502 from the forge answers 200 with the saved
    read and `stale` set. Without a saved read those are errors. A
    `cached=true` answer may carry `current`, which says the live read can
    be skipped (see `MilestoneIssues.current`).

    Where `cached=true` finds nothing saved, a first-page read of `open` or
    `all` issues of a milestone the dashboard holds an open issue of is not
    a 404: it answers 200 from those open issues, newest first, with
    `complete` false and `closedCount` null. The client draws it and then
    asks again without `cached`. Closed issues, a `cursor` and a milestone
    with no open issue stay the 404.

    `state` picks which issues are listed: `open`, `closed` or `all`
    (the default). A dialog that shows an Open group and then a Closed
    group asks for each with its own `state`, and keeps one cursor for
    each. Items are ordered by issue number, newest first, within any
    `state`. On GitHub a cursor marks an issue, so it stays valid while
    issues close. On Forgejo it marks a page number, so an issue that
    changes state between two pages can be skipped or listed twice. A
    page holds at most `limit` issues. When more remain, `nextCursor` is the cursor for
    the next page and `moreUrl` is the milestone's issue list on the
    forge. `moreUrl` is null when nothing is cut off, which is when
    `nextCursor` is null. A cursor that lands past the last issue,
    because issues closed while a client was paging, answers 200 with
    empty `items` and a null `nextCursor`, and is not saved.

    Each item is the Issues overview row (see `MilestoneIssue`) with its
    `state`, `closedAt` and `closedBy`. The pull requests that link to an
    issue are not repeated in each item. They come from the pull requests
    the dashboard already holds, so a read costs the forge no request for
    them, and they are the open ones only: a pull request that merged or
    closed is not in `linked`, and has no CI. An item's `linked` names
    each by a key into the top-level `pullRequests` map, which holds each
    pull request's CI and checks once, with the relation to that issue.
    The relations are the ones the overview row uses.

    `openCount`, `closedCount` and `items` are for this repository's
    milestone only, so a page that merges same-named milestones from
    several repositories adds them up itself. The two counts cover the
    whole milestone whatever `state` is asked for, so they don't change
    from one page or `state` to the next. They count issues only, pull
    requests left out, and so do `Milestone.openCount` and
    `Milestone.closedCount` everywhere else. The chip and this list agree.

    Args:
        forge (Forge):
        owner (str):
        repo (str):
        number (int):
        cursor (str | Unset):
        state (GetMilestoneIssuesState | Unset):  Default: GetMilestoneIssuesState.ALL.
        limit (int | Unset):  Default: 30.
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MilestoneIssues | RateLimitedError
     """


    return sync_detailed(
        forge=forge,
owner=owner,
repo=repo,
number=number,
client=client,
cursor=cursor,
state=state,
limit=limit,
cached=cached,

    ).parsed

async def asyncio_detailed(
    forge: Forge,
    owner: str,
    repo: str,
    number: int,
    *,
    client: AuthenticatedClient,
    cursor: str | Unset = UNSET,
    state: GetMilestoneIssuesState | Unset = GetMilestoneIssuesState.ALL,
    limit: int | Unset = 30,
    cached: bool | Unset = UNSET,

) -> Response[Error | MilestoneIssues | RateLimitedError]:
    """ Read one milestone's issues, open and closed, on demand

     What the milestone dialog lists: the issues in one milestone of one
    repository, open and closed, as the Issues overview draws a row. The
    read happens only when a dialog opens. The closed issues are never
    part of GET /api/v1/dashboard's snapshot or its stream.

    A milestone belongs to one repository, so this answers for one
    repository. A page that merges same-named milestones from several
    repositories makes one call per repository and merges the answers
    itself. `limit`, `cursor`, `nextCursor` and `moreUrl` are all per
    repository, one call each.

    The answer is saved with the other details. Reading follows
    GET /api/v1/issues/details: `cached=true` answers with the saved read
    or a 404, and a 429 or 502 from the forge answers 200 with the saved
    read and `stale` set. Without a saved read those are errors. A
    `cached=true` answer may carry `current`, which says the live read can
    be skipped (see `MilestoneIssues.current`).

    Where `cached=true` finds nothing saved, a first-page read of `open` or
    `all` issues of a milestone the dashboard holds an open issue of is not
    a 404: it answers 200 from those open issues, newest first, with
    `complete` false and `closedCount` null. The client draws it and then
    asks again without `cached`. Closed issues, a `cursor` and a milestone
    with no open issue stay the 404.

    `state` picks which issues are listed: `open`, `closed` or `all`
    (the default). A dialog that shows an Open group and then a Closed
    group asks for each with its own `state`, and keeps one cursor for
    each. Items are ordered by issue number, newest first, within any
    `state`. On GitHub a cursor marks an issue, so it stays valid while
    issues close. On Forgejo it marks a page number, so an issue that
    changes state between two pages can be skipped or listed twice. A
    page holds at most `limit` issues. When more remain, `nextCursor` is the cursor for
    the next page and `moreUrl` is the milestone's issue list on the
    forge. `moreUrl` is null when nothing is cut off, which is when
    `nextCursor` is null. A cursor that lands past the last issue,
    because issues closed while a client was paging, answers 200 with
    empty `items` and a null `nextCursor`, and is not saved.

    Each item is the Issues overview row (see `MilestoneIssue`) with its
    `state`, `closedAt` and `closedBy`. The pull requests that link to an
    issue are not repeated in each item. They come from the pull requests
    the dashboard already holds, so a read costs the forge no request for
    them, and they are the open ones only: a pull request that merged or
    closed is not in `linked`, and has no CI. An item's `linked` names
    each by a key into the top-level `pullRequests` map, which holds each
    pull request's CI and checks once, with the relation to that issue.
    The relations are the ones the overview row uses.

    `openCount`, `closedCount` and `items` are for this repository's
    milestone only, so a page that merges same-named milestones from
    several repositories adds them up itself. The two counts cover the
    whole milestone whatever `state` is asked for, so they don't change
    from one page or `state` to the next. They count issues only, pull
    requests left out, and so do `Milestone.openCount` and
    `Milestone.closedCount` everywhere else. The chip and this list agree.

    Args:
        forge (Forge):
        owner (str):
        repo (str):
        number (int):
        cursor (str | Unset):
        state (GetMilestoneIssuesState | Unset):  Default: GetMilestoneIssuesState.ALL.
        limit (int | Unset):  Default: 30.
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MilestoneIssues | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
owner=owner,
repo=repo,
number=number,
cursor=cursor,
state=state,
limit=limit,
cached=cached,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    forge: Forge,
    owner: str,
    repo: str,
    number: int,
    *,
    client: AuthenticatedClient,
    cursor: str | Unset = UNSET,
    state: GetMilestoneIssuesState | Unset = GetMilestoneIssuesState.ALL,
    limit: int | Unset = 30,
    cached: bool | Unset = UNSET,

) -> Error | MilestoneIssues | RateLimitedError | None:
    """ Read one milestone's issues, open and closed, on demand

     What the milestone dialog lists: the issues in one milestone of one
    repository, open and closed, as the Issues overview draws a row. The
    read happens only when a dialog opens. The closed issues are never
    part of GET /api/v1/dashboard's snapshot or its stream.

    A milestone belongs to one repository, so this answers for one
    repository. A page that merges same-named milestones from several
    repositories makes one call per repository and merges the answers
    itself. `limit`, `cursor`, `nextCursor` and `moreUrl` are all per
    repository, one call each.

    The answer is saved with the other details. Reading follows
    GET /api/v1/issues/details: `cached=true` answers with the saved read
    or a 404, and a 429 or 502 from the forge answers 200 with the saved
    read and `stale` set. Without a saved read those are errors. A
    `cached=true` answer may carry `current`, which says the live read can
    be skipped (see `MilestoneIssues.current`).

    Where `cached=true` finds nothing saved, a first-page read of `open` or
    `all` issues of a milestone the dashboard holds an open issue of is not
    a 404: it answers 200 from those open issues, newest first, with
    `complete` false and `closedCount` null. The client draws it and then
    asks again without `cached`. Closed issues, a `cursor` and a milestone
    with no open issue stay the 404.

    `state` picks which issues are listed: `open`, `closed` or `all`
    (the default). A dialog that shows an Open group and then a Closed
    group asks for each with its own `state`, and keeps one cursor for
    each. Items are ordered by issue number, newest first, within any
    `state`. On GitHub a cursor marks an issue, so it stays valid while
    issues close. On Forgejo it marks a page number, so an issue that
    changes state between two pages can be skipped or listed twice. A
    page holds at most `limit` issues. When more remain, `nextCursor` is the cursor for
    the next page and `moreUrl` is the milestone's issue list on the
    forge. `moreUrl` is null when nothing is cut off, which is when
    `nextCursor` is null. A cursor that lands past the last issue,
    because issues closed while a client was paging, answers 200 with
    empty `items` and a null `nextCursor`, and is not saved.

    Each item is the Issues overview row (see `MilestoneIssue`) with its
    `state`, `closedAt` and `closedBy`. The pull requests that link to an
    issue are not repeated in each item. They come from the pull requests
    the dashboard already holds, so a read costs the forge no request for
    them, and they are the open ones only: a pull request that merged or
    closed is not in `linked`, and has no CI. An item's `linked` names
    each by a key into the top-level `pullRequests` map, which holds each
    pull request's CI and checks once, with the relation to that issue.
    The relations are the ones the overview row uses.

    `openCount`, `closedCount` and `items` are for this repository's
    milestone only, so a page that merges same-named milestones from
    several repositories adds them up itself. The two counts cover the
    whole milestone whatever `state` is asked for, so they don't change
    from one page or `state` to the next. They count issues only, pull
    requests left out, and so do `Milestone.openCount` and
    `Milestone.closedCount` everywhere else. The chip and this list agree.

    Args:
        forge (Forge):
        owner (str):
        repo (str):
        number (int):
        cursor (str | Unset):
        state (GetMilestoneIssuesState | Unset):  Default: GetMilestoneIssuesState.ALL.
        limit (int | Unset):  Default: 30.
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MilestoneIssues | RateLimitedError
     """


    return (await asyncio_detailed(
        forge=forge,
owner=owner,
repo=repo,
number=number,
client=client,
cursor=cursor,
state=state,
limit=limit,
cached=cached,

    )).parsed
