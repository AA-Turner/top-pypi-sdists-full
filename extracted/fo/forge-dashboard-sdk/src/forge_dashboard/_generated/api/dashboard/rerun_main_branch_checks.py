from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.action_error import ActionError
from ...models.error import Error
from ...models.main_branch_rerun_request import MainBranchRerunRequest
from typing import cast



def _get_kwargs(
    *,
    body: MainBranchRerunRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/main-branches/rerun-checks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> ActionError | Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 403:
        response_403 = ActionError.from_dict(response.json())



        return response_403

    if response.status_code == 404:
        response_404 = ActionError.from_dict(response.json())



        return response_404

    if response.status_code == 409:
        response_409 = ActionError.from_dict(response.json())



        return response_409

    if response.status_code == 429:
        response_429 = ActionError.from_dict(response.json())



        return response_429

    if response.status_code == 502:
        response_502 = ActionError.from_dict(response.json())



        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[ActionError | Any | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: MainBranchRerunRequest,

) -> Response[ActionError | Any | Error]:
    """ Rerun only the failed jobs of a repository's default-branch pipeline, on the signed-in user's behalf

     The branch twin of POST /api/v1/pull-requests/rerun-checks. Asks the forge
    to rerun the failed jobs of the Actions workflow runs on the commit
    the branch's job list shows, and no run without a failed job. It
    answers once the forge has queued them, not when they finish, so a
    client shows a queued state and lets the next refresh carry the result.
    On Forgejo the jobs that need a rerun job restart with it, and a run
    that a newer run of its workflow replaced on the row is left alone.

    The Main branches page offers it when a job of the row has failed. On
    Forgejo that can be a job in a run still running or waiting (blocked and
    unknown count as waiting), and this call restarts it, while the row's
    `status` reads `running` unless another run on the commit has already
    failed. When the job list of such a run, or of a cancelled one, can't be
    read, the call fails and nothing restarts. When it is cut short (more
    jobs than the dashboard reads, or an instance that doesn't page its
    answer), a failed run goes again as a whole, passed jobs included, and a
    cancelled or still-going run is refused with `run_too_large` (409). A row with a
    `jobsTruncated` run is drawn from its `status`, so the page can show it
    running and still offer this call, which fails if it has to read the cut
    list. A failed check that isn't an Actions job (a third-party check, a
    legacy status, an external CI) can't be rerun here and is skipped.
    Refusals are an `ActionError`; a 409 means the branch has no failed job
    to rerun, or that the forge is a Forgejo older than version 17, which
    has no rerun route (the `rerun_unsupported` block on `allowedActions`
    says so beforehand). On Forgejo the version is checked before the runs are
    looked up, as for a pull request, and a refusal that comes after some
    jobs restarted ends with which jobs restarted and which did not.

    Args:
        body (MainBranchRerunRequest): Which repository's default branch to rerun the failed
            checks of.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Any | Error]
     """


    kwargs = _get_kwargs(
        body=body,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    body: MainBranchRerunRequest,

) -> ActionError | Any | Error | None:
    """ Rerun only the failed jobs of a repository's default-branch pipeline, on the signed-in user's behalf

     The branch twin of POST /api/v1/pull-requests/rerun-checks. Asks the forge
    to rerun the failed jobs of the Actions workflow runs on the commit
    the branch's job list shows, and no run without a failed job. It
    answers once the forge has queued them, not when they finish, so a
    client shows a queued state and lets the next refresh carry the result.
    On Forgejo the jobs that need a rerun job restart with it, and a run
    that a newer run of its workflow replaced on the row is left alone.

    The Main branches page offers it when a job of the row has failed. On
    Forgejo that can be a job in a run still running or waiting (blocked and
    unknown count as waiting), and this call restarts it, while the row's
    `status` reads `running` unless another run on the commit has already
    failed. When the job list of such a run, or of a cancelled one, can't be
    read, the call fails and nothing restarts. When it is cut short (more
    jobs than the dashboard reads, or an instance that doesn't page its
    answer), a failed run goes again as a whole, passed jobs included, and a
    cancelled or still-going run is refused with `run_too_large` (409). A row with a
    `jobsTruncated` run is drawn from its `status`, so the page can show it
    running and still offer this call, which fails if it has to read the cut
    list. A failed check that isn't an Actions job (a third-party check, a
    legacy status, an external CI) can't be rerun here and is skipped.
    Refusals are an `ActionError`; a 409 means the branch has no failed job
    to rerun, or that the forge is a Forgejo older than version 17, which
    has no rerun route (the `rerun_unsupported` block on `allowedActions`
    says so beforehand). On Forgejo the version is checked before the runs are
    looked up, as for a pull request, and a refusal that comes after some
    jobs restarted ends with which jobs restarted and which did not.

    Args:
        body (MainBranchRerunRequest): Which repository's default branch to rerun the failed
            checks of.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Any | Error
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: MainBranchRerunRequest,

) -> Response[ActionError | Any | Error]:
    """ Rerun only the failed jobs of a repository's default-branch pipeline, on the signed-in user's behalf

     The branch twin of POST /api/v1/pull-requests/rerun-checks. Asks the forge
    to rerun the failed jobs of the Actions workflow runs on the commit
    the branch's job list shows, and no run without a failed job. It
    answers once the forge has queued them, not when they finish, so a
    client shows a queued state and lets the next refresh carry the result.
    On Forgejo the jobs that need a rerun job restart with it, and a run
    that a newer run of its workflow replaced on the row is left alone.

    The Main branches page offers it when a job of the row has failed. On
    Forgejo that can be a job in a run still running or waiting (blocked and
    unknown count as waiting), and this call restarts it, while the row's
    `status` reads `running` unless another run on the commit has already
    failed. When the job list of such a run, or of a cancelled one, can't be
    read, the call fails and nothing restarts. When it is cut short (more
    jobs than the dashboard reads, or an instance that doesn't page its
    answer), a failed run goes again as a whole, passed jobs included, and a
    cancelled or still-going run is refused with `run_too_large` (409). A row with a
    `jobsTruncated` run is drawn from its `status`, so the page can show it
    running and still offer this call, which fails if it has to read the cut
    list. A failed check that isn't an Actions job (a third-party check, a
    legacy status, an external CI) can't be rerun here and is skipped.
    Refusals are an `ActionError`; a 409 means the branch has no failed job
    to rerun, or that the forge is a Forgejo older than version 17, which
    has no rerun route (the `rerun_unsupported` block on `allowedActions`
    says so beforehand). On Forgejo the version is checked before the runs are
    looked up, as for a pull request, and a refusal that comes after some
    jobs restarted ends with which jobs restarted and which did not.

    Args:
        body (MainBranchRerunRequest): Which repository's default branch to rerun the failed
            checks of.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Any | Error]
     """


    kwargs = _get_kwargs(
        body=body,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    body: MainBranchRerunRequest,

) -> ActionError | Any | Error | None:
    """ Rerun only the failed jobs of a repository's default-branch pipeline, on the signed-in user's behalf

     The branch twin of POST /api/v1/pull-requests/rerun-checks. Asks the forge
    to rerun the failed jobs of the Actions workflow runs on the commit
    the branch's job list shows, and no run without a failed job. It
    answers once the forge has queued them, not when they finish, so a
    client shows a queued state and lets the next refresh carry the result.
    On Forgejo the jobs that need a rerun job restart with it, and a run
    that a newer run of its workflow replaced on the row is left alone.

    The Main branches page offers it when a job of the row has failed. On
    Forgejo that can be a job in a run still running or waiting (blocked and
    unknown count as waiting), and this call restarts it, while the row's
    `status` reads `running` unless another run on the commit has already
    failed. When the job list of such a run, or of a cancelled one, can't be
    read, the call fails and nothing restarts. When it is cut short (more
    jobs than the dashboard reads, or an instance that doesn't page its
    answer), a failed run goes again as a whole, passed jobs included, and a
    cancelled or still-going run is refused with `run_too_large` (409). A row with a
    `jobsTruncated` run is drawn from its `status`, so the page can show it
    running and still offer this call, which fails if it has to read the cut
    list. A failed check that isn't an Actions job (a third-party check, a
    legacy status, an external CI) can't be rerun here and is skipped.
    Refusals are an `ActionError`; a 409 means the branch has no failed job
    to rerun, or that the forge is a Forgejo older than version 17, which
    has no rerun route (the `rerun_unsupported` block on `allowedActions`
    says so beforehand). On Forgejo the version is checked before the runs are
    looked up, as for a pull request, and a refusal that comes after some
    jobs restarted ends with which jobs restarted and which did not.

    Args:
        body (MainBranchRerunRequest): Which repository's default branch to rerun the failed
            checks of.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Any | Error
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
