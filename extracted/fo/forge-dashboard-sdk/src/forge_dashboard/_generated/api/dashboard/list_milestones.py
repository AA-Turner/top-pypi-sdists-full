from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.list_milestones_due import ListMilestonesDue
from ...models.list_milestones_sort import ListMilestonesSort
from ...models.list_milestones_state import ListMilestonesState
from ...models.milestone_list import MilestoneList
from ...types import UNSET, Unset
from typing import cast
import datetime



def _get_kwargs(
    *,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    state: ListMilestonesState | Unset = UNSET,
    due: ListMilestonesDue | Unset = UNSET,
    today: datetime.date | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListMilestonesSort | Unset = UNSET,
    page: int | Unset = UNSET,
    per_page: int | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_forge: str | Unset = UNSET
    if not isinstance(forge, Unset):
        json_forge = forge.value

    params["forge"] = json_forge

    params["repository"] = repository

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    json_due: str | Unset = UNSET
    if not isinstance(due, Unset):
        json_due = due.value

    params["due"] = json_due

    json_today: str | Unset = UNSET
    if not isinstance(today, Unset):
        json_today = today.isoformat()
    params["today"] = json_today

    params["q"] = q

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params["page"] = page

    params["perPage"] = per_page


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/milestones",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | MilestoneList | None:
    if response.status_code == 200:
        response_200 = MilestoneList.from_dict(response.json())



        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | MilestoneList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    state: ListMilestonesState | Unset = UNSET,
    due: ListMilestonesDue | Unset = UNSET,
    today: datetime.date | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListMilestonesSort | Unset = UNSET,
    page: int | Unset = UNSET,
    per_page: int | Unset = UNSET,

) -> Response[Error | MilestoneList]:
    """ List the milestones of every repository, open and closed

     The milestones of the connected repositories, open and closed, with the
    facts to show them: title, description, state, due date, how many issues
    are open and closed, and when it last changed. A repository ignored for
    pull requests, or no longer tracked, is left out. A milestone with no
    open issues is listed with its closed count. The server states facts
    only: whether a milestone is overdue or done is for the caller to
    decide from `dueOn` and the counts.

    The server keeps the list. It reads each repository's milestones from
    the forge once, then keeps them current, so this request never reads a
    forge. A delivery can be lost, so a GitHub repository is also read
    again every six hours. GitHub sends a webhook for a milestone created,
    edited, closed, reopened or deleted, which is applied as it arrives,
    and for the issues in it, which moves the counts after a short delay. Forgejo has no
    webhook for a milestone itself, only for an issue or pull request
    gaining or losing one. Any issue or pull request event of a Forgejo
    repository, and a milestone event, marks its list stale, and the list
    is read again within a minute or two. A Forgejo milestone edited,
    closed or deleted with no issue activity near it is picked up by the
    full read each repository gets about every hour. `forges[].lastReadAt`
    says how recent the list is.

    `openCount` and `closedCount` count issues only, pull requests not
    included, as the milestone's issues list does.

    Without `page` or `perPage` the reply holds every matching milestone.
    With either, it holds one page, along with `total`, `all`, `page`,
    `perPage` and `counts`, and needs `today`. Each figure in `counts` is
    over the milestones the other filters leave, so it says how many
    choosing that option would list. `repository` and `q` apply to every
    figure.

    A milestone is overdue when it is open and due before `today`, and in
    the next 14 days when it is open and due from `today` to 14 days after
    it. The server takes `today` from the caller, so it follows the
    reader's time zone.

    Args:
        forge (Forge | Unset):
        repository (str | Unset):
        state (ListMilestonesState | Unset):
        due (ListMilestonesDue | Unset):
        today (datetime.date | Unset):
        q (str | Unset):
        sort (ListMilestonesSort | Unset):
        page (int | Unset):
        per_page (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MilestoneList]
     """


    kwargs = _get_kwargs(
        forge=forge,
repository=repository,
state=state,
due=due,
today=today,
q=q,
sort=sort,
page=page,
per_page=per_page,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    state: ListMilestonesState | Unset = UNSET,
    due: ListMilestonesDue | Unset = UNSET,
    today: datetime.date | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListMilestonesSort | Unset = UNSET,
    page: int | Unset = UNSET,
    per_page: int | Unset = UNSET,

) -> Error | MilestoneList | None:
    """ List the milestones of every repository, open and closed

     The milestones of the connected repositories, open and closed, with the
    facts to show them: title, description, state, due date, how many issues
    are open and closed, and when it last changed. A repository ignored for
    pull requests, or no longer tracked, is left out. A milestone with no
    open issues is listed with its closed count. The server states facts
    only: whether a milestone is overdue or done is for the caller to
    decide from `dueOn` and the counts.

    The server keeps the list. It reads each repository's milestones from
    the forge once, then keeps them current, so this request never reads a
    forge. A delivery can be lost, so a GitHub repository is also read
    again every six hours. GitHub sends a webhook for a milestone created,
    edited, closed, reopened or deleted, which is applied as it arrives,
    and for the issues in it, which moves the counts after a short delay. Forgejo has no
    webhook for a milestone itself, only for an issue or pull request
    gaining or losing one. Any issue or pull request event of a Forgejo
    repository, and a milestone event, marks its list stale, and the list
    is read again within a minute or two. A Forgejo milestone edited,
    closed or deleted with no issue activity near it is picked up by the
    full read each repository gets about every hour. `forges[].lastReadAt`
    says how recent the list is.

    `openCount` and `closedCount` count issues only, pull requests not
    included, as the milestone's issues list does.

    Without `page` or `perPage` the reply holds every matching milestone.
    With either, it holds one page, along with `total`, `all`, `page`,
    `perPage` and `counts`, and needs `today`. Each figure in `counts` is
    over the milestones the other filters leave, so it says how many
    choosing that option would list. `repository` and `q` apply to every
    figure.

    A milestone is overdue when it is open and due before `today`, and in
    the next 14 days when it is open and due from `today` to 14 days after
    it. The server takes `today` from the caller, so it follows the
    reader's time zone.

    Args:
        forge (Forge | Unset):
        repository (str | Unset):
        state (ListMilestonesState | Unset):
        due (ListMilestonesDue | Unset):
        today (datetime.date | Unset):
        q (str | Unset):
        sort (ListMilestonesSort | Unset):
        page (int | Unset):
        per_page (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MilestoneList
     """


    return sync_detailed(
        client=client,
forge=forge,
repository=repository,
state=state,
due=due,
today=today,
q=q,
sort=sort,
page=page,
per_page=per_page,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    state: ListMilestonesState | Unset = UNSET,
    due: ListMilestonesDue | Unset = UNSET,
    today: datetime.date | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListMilestonesSort | Unset = UNSET,
    page: int | Unset = UNSET,
    per_page: int | Unset = UNSET,

) -> Response[Error | MilestoneList]:
    """ List the milestones of every repository, open and closed

     The milestones of the connected repositories, open and closed, with the
    facts to show them: title, description, state, due date, how many issues
    are open and closed, and when it last changed. A repository ignored for
    pull requests, or no longer tracked, is left out. A milestone with no
    open issues is listed with its closed count. The server states facts
    only: whether a milestone is overdue or done is for the caller to
    decide from `dueOn` and the counts.

    The server keeps the list. It reads each repository's milestones from
    the forge once, then keeps them current, so this request never reads a
    forge. A delivery can be lost, so a GitHub repository is also read
    again every six hours. GitHub sends a webhook for a milestone created,
    edited, closed, reopened or deleted, which is applied as it arrives,
    and for the issues in it, which moves the counts after a short delay. Forgejo has no
    webhook for a milestone itself, only for an issue or pull request
    gaining or losing one. Any issue or pull request event of a Forgejo
    repository, and a milestone event, marks its list stale, and the list
    is read again within a minute or two. A Forgejo milestone edited,
    closed or deleted with no issue activity near it is picked up by the
    full read each repository gets about every hour. `forges[].lastReadAt`
    says how recent the list is.

    `openCount` and `closedCount` count issues only, pull requests not
    included, as the milestone's issues list does.

    Without `page` or `perPage` the reply holds every matching milestone.
    With either, it holds one page, along with `total`, `all`, `page`,
    `perPage` and `counts`, and needs `today`. Each figure in `counts` is
    over the milestones the other filters leave, so it says how many
    choosing that option would list. `repository` and `q` apply to every
    figure.

    A milestone is overdue when it is open and due before `today`, and in
    the next 14 days when it is open and due from `today` to 14 days after
    it. The server takes `today` from the caller, so it follows the
    reader's time zone.

    Args:
        forge (Forge | Unset):
        repository (str | Unset):
        state (ListMilestonesState | Unset):
        due (ListMilestonesDue | Unset):
        today (datetime.date | Unset):
        q (str | Unset):
        sort (ListMilestonesSort | Unset):
        page (int | Unset):
        per_page (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MilestoneList]
     """


    kwargs = _get_kwargs(
        forge=forge,
repository=repository,
state=state,
due=due,
today=today,
q=q,
sort=sort,
page=page,
per_page=per_page,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    forge: Forge | Unset = UNSET,
    repository: str | Unset = UNSET,
    state: ListMilestonesState | Unset = UNSET,
    due: ListMilestonesDue | Unset = UNSET,
    today: datetime.date | Unset = UNSET,
    q: str | Unset = UNSET,
    sort: ListMilestonesSort | Unset = UNSET,
    page: int | Unset = UNSET,
    per_page: int | Unset = UNSET,

) -> Error | MilestoneList | None:
    """ List the milestones of every repository, open and closed

     The milestones of the connected repositories, open and closed, with the
    facts to show them: title, description, state, due date, how many issues
    are open and closed, and when it last changed. A repository ignored for
    pull requests, or no longer tracked, is left out. A milestone with no
    open issues is listed with its closed count. The server states facts
    only: whether a milestone is overdue or done is for the caller to
    decide from `dueOn` and the counts.

    The server keeps the list. It reads each repository's milestones from
    the forge once, then keeps them current, so this request never reads a
    forge. A delivery can be lost, so a GitHub repository is also read
    again every six hours. GitHub sends a webhook for a milestone created,
    edited, closed, reopened or deleted, which is applied as it arrives,
    and for the issues in it, which moves the counts after a short delay. Forgejo has no
    webhook for a milestone itself, only for an issue or pull request
    gaining or losing one. Any issue or pull request event of a Forgejo
    repository, and a milestone event, marks its list stale, and the list
    is read again within a minute or two. A Forgejo milestone edited,
    closed or deleted with no issue activity near it is picked up by the
    full read each repository gets about every hour. `forges[].lastReadAt`
    says how recent the list is.

    `openCount` and `closedCount` count issues only, pull requests not
    included, as the milestone's issues list does.

    Without `page` or `perPage` the reply holds every matching milestone.
    With either, it holds one page, along with `total`, `all`, `page`,
    `perPage` and `counts`, and needs `today`. Each figure in `counts` is
    over the milestones the other filters leave, so it says how many
    choosing that option would list. `repository` and `q` apply to every
    figure.

    A milestone is overdue when it is open and due before `today`, and in
    the next 14 days when it is open and due from `today` to 14 days after
    it. The server takes `today` from the caller, so it follows the
    reader's time zone.

    Args:
        forge (Forge | Unset):
        repository (str | Unset):
        state (ListMilestonesState | Unset):
        due (ListMilestonesDue | Unset):
        today (datetime.date | Unset):
        q (str | Unset):
        sort (ListMilestonesSort | Unset):
        page (int | Unset):
        per_page (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MilestoneList
     """


    return (await asyncio_detailed(
        client=client,
forge=forge,
repository=repository,
state=state,
due=due,
today=today,
q=q,
sort=sort,
page=page,
per_page=per_page,

    )).parsed
