from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.pull_request_checks import PullRequestChecks
from ...models.rate_limited_error import RateLimitedError
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_forge = forge.value
    params["forge"] = json_forge

    params["fullName"] = full_name

    params["number"] = number

    params["cached"] = cached


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/pull-requests/checks",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | PullRequestChecks | RateLimitedError | None:
    if response.status_code == 200:
        response_200 = PullRequestChecks.from_dict(response.json())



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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | PullRequestChecks | RateLimitedError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Response[Error | PullRequestChecks | RateLimitedError]:
    """ Read a pull request's checks, or the copy the server kept of the last read

     Every job of the pull request's head commit, as the pipeline dialog
    lists them: the `checks` of `RunEvent`, in one answer. The dialog
    otherwise reads them from the `run` events of the dashboard stream.

    Without `cached` this reads the forge, on GitHub and Forgejo alike, at
    the cost `get_pull_request_checks` states, and keeps the read.

    With `cached=true` the forge is never asked. The answer is the last read
    kept for this pull request when it is still good, and the same `checks`
    a read made then returned. It is good when all of these hold:

    - it was read no more than a minute ago;
    - no `check_run`, `workflow_run` or `status` delivery for the head
      commit arrived since the read began;
    - the pull request's head commit, and the row the dashboard lists for it
      (its CI state, check counts, newest status), are those the read was made
      against.

    Forgejo sends no event for a commit status, so nothing could say its copy
    went out of date: with `cached` it is always a miss, and the client reads
    as before.

    Where it is not good, or nothing was kept, the answer is 404 and says
    so: the client reads without `cached`, as it did before. It is never a
    stale list, so a 200 may be shown at once. Copies are held in memory, so
    a restart is a miss. The kept copy of one pull request is replaced by
    every read of it, whoever asked: this endpoint, the dashboard stream or
    `get_pull_request_checks`.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PullRequestChecks | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
number=number,
cached=cached,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Error | PullRequestChecks | RateLimitedError | None:
    """ Read a pull request's checks, or the copy the server kept of the last read

     Every job of the pull request's head commit, as the pipeline dialog
    lists them: the `checks` of `RunEvent`, in one answer. The dialog
    otherwise reads them from the `run` events of the dashboard stream.

    Without `cached` this reads the forge, on GitHub and Forgejo alike, at
    the cost `get_pull_request_checks` states, and keeps the read.

    With `cached=true` the forge is never asked. The answer is the last read
    kept for this pull request when it is still good, and the same `checks`
    a read made then returned. It is good when all of these hold:

    - it was read no more than a minute ago;
    - no `check_run`, `workflow_run` or `status` delivery for the head
      commit arrived since the read began;
    - the pull request's head commit, and the row the dashboard lists for it
      (its CI state, check counts, newest status), are those the read was made
      against.

    Forgejo sends no event for a commit status, so nothing could say its copy
    went out of date: with `cached` it is always a miss, and the client reads
    as before.

    Where it is not good, or nothing was kept, the answer is 404 and says
    so: the client reads without `cached`, as it did before. It is never a
    stale list, so a 200 may be shown at once. Copies are held in memory, so
    a restart is a miss. The kept copy of one pull request is replaced by
    every read of it, whoever asked: this endpoint, the dashboard stream or
    `get_pull_request_checks`.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PullRequestChecks | RateLimitedError
     """


    return sync_detailed(
        client=client,
forge=forge,
full_name=full_name,
number=number,
cached=cached,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Response[Error | PullRequestChecks | RateLimitedError]:
    """ Read a pull request's checks, or the copy the server kept of the last read

     Every job of the pull request's head commit, as the pipeline dialog
    lists them: the `checks` of `RunEvent`, in one answer. The dialog
    otherwise reads them from the `run` events of the dashboard stream.

    Without `cached` this reads the forge, on GitHub and Forgejo alike, at
    the cost `get_pull_request_checks` states, and keeps the read.

    With `cached=true` the forge is never asked. The answer is the last read
    kept for this pull request when it is still good, and the same `checks`
    a read made then returned. It is good when all of these hold:

    - it was read no more than a minute ago;
    - no `check_run`, `workflow_run` or `status` delivery for the head
      commit arrived since the read began;
    - the pull request's head commit, and the row the dashboard lists for it
      (its CI state, check counts, newest status), are those the read was made
      against.

    Forgejo sends no event for a commit status, so nothing could say its copy
    went out of date: with `cached` it is always a miss, and the client reads
    as before.

    Where it is not good, or nothing was kept, the answer is 404 and says
    so: the client reads without `cached`, as it did before. It is never a
    stale list, so a 200 may be shown at once. Copies are held in memory, so
    a restart is a miss. The kept copy of one pull request is replaced by
    every read of it, whoever asked: this endpoint, the dashboard stream or
    `get_pull_request_checks`.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PullRequestChecks | RateLimitedError]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
number=number,
cached=cached,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    number: int,
    cached: bool | Unset = UNSET,

) -> Error | PullRequestChecks | RateLimitedError | None:
    """ Read a pull request's checks, or the copy the server kept of the last read

     Every job of the pull request's head commit, as the pipeline dialog
    lists them: the `checks` of `RunEvent`, in one answer. The dialog
    otherwise reads them from the `run` events of the dashboard stream.

    Without `cached` this reads the forge, on GitHub and Forgejo alike, at
    the cost `get_pull_request_checks` states, and keeps the read.

    With `cached=true` the forge is never asked. The answer is the last read
    kept for this pull request when it is still good, and the same `checks`
    a read made then returned. It is good when all of these hold:

    - it was read no more than a minute ago;
    - no `check_run`, `workflow_run` or `status` delivery for the head
      commit arrived since the read began;
    - the pull request's head commit, and the row the dashboard lists for it
      (its CI state, check counts, newest status), are those the read was made
      against.

    Forgejo sends no event for a commit status, so nothing could say its copy
    went out of date: with `cached` it is always a miss, and the client reads
    as before.

    Where it is not good, or nothing was kept, the answer is 404 and says
    so: the client reads without `cached`, as it did before. It is never a
    stale list, so a 200 may be shown at once. Copies are held in memory, so
    a restart is a miss. The kept copy of one pull request is replaced by
    every read of it, whoever asked: this endpoint, the dashboard stream or
    `get_pull_request_checks`.

    Args:
        forge (Forge):
        full_name (str):
        number (int):
        cached (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PullRequestChecks | RateLimitedError
     """


    return (await asyncio_detailed(
        client=client,
forge=forge,
full_name=full_name,
number=number,
cached=cached,

    )).parsed
