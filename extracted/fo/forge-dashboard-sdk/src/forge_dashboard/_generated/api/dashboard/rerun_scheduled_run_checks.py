from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.action_error import ActionError
from ...models.error import Error
from ...models.scheduled_rerun_request import ScheduledRerunRequest
from typing import cast



def _get_kwargs(
    *,
    body: ScheduledRerunRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/scheduled-workflows/rerun-checks",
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
        response_404 = Error.from_dict(response.json())



        return response_404

    if response.status_code == 409:
        response_409 = ActionError.from_dict(response.json())



        return response_409

    if response.status_code == 429:
        response_429 = ActionError.from_dict(response.json())



        return response_429

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if response.status_code == 502:
        response_502 = ActionError.from_dict(response.json())



        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())



        return response_503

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
    body: ScheduledRerunRequest,

) -> Response[ActionError | Any | Error]:
    """ Rerun the failed jobs of a failed scheduled run, on the signed-in user's behalf

     Asks the forge to rerun the failed jobs of the failed scheduled run the
    dashboard keeps for one workflow: the one behind a row's
    `scheduledFailures`. The caller names the workflow, never the run. It
    answers once the forge has queued the jobs, not when they finish. The
    rerun keeps the run's id, so one that passes ends the workflow's streak
    of failures.

    `rerun` on a `ScheduledFailure` or a `ScheduledWorkflow` says
    beforehand whether this works. When it says no, the call answers 409 with
    an `ActionError` and the forge is not asked. A connection that lacks the
    permission to rerun is only found out here, as a 403.

    Only for a repository the dashboard tracks.

    Args:
        body (ScheduledRerunRequest):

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
    body: ScheduledRerunRequest,

) -> ActionError | Any | Error | None:
    """ Rerun the failed jobs of a failed scheduled run, on the signed-in user's behalf

     Asks the forge to rerun the failed jobs of the failed scheduled run the
    dashboard keeps for one workflow: the one behind a row's
    `scheduledFailures`. The caller names the workflow, never the run. It
    answers once the forge has queued the jobs, not when they finish. The
    rerun keeps the run's id, so one that passes ends the workflow's streak
    of failures.

    `rerun` on a `ScheduledFailure` or a `ScheduledWorkflow` says
    beforehand whether this works. When it says no, the call answers 409 with
    an `ActionError` and the forge is not asked. A connection that lacks the
    permission to rerun is only found out here, as a 403.

    Only for a repository the dashboard tracks.

    Args:
        body (ScheduledRerunRequest):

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
    body: ScheduledRerunRequest,

) -> Response[ActionError | Any | Error]:
    """ Rerun the failed jobs of a failed scheduled run, on the signed-in user's behalf

     Asks the forge to rerun the failed jobs of the failed scheduled run the
    dashboard keeps for one workflow: the one behind a row's
    `scheduledFailures`. The caller names the workflow, never the run. It
    answers once the forge has queued the jobs, not when they finish. The
    rerun keeps the run's id, so one that passes ends the workflow's streak
    of failures.

    `rerun` on a `ScheduledFailure` or a `ScheduledWorkflow` says
    beforehand whether this works. When it says no, the call answers 409 with
    an `ActionError` and the forge is not asked. A connection that lacks the
    permission to rerun is only found out here, as a 403.

    Only for a repository the dashboard tracks.

    Args:
        body (ScheduledRerunRequest):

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
    body: ScheduledRerunRequest,

) -> ActionError | Any | Error | None:
    """ Rerun the failed jobs of a failed scheduled run, on the signed-in user's behalf

     Asks the forge to rerun the failed jobs of the failed scheduled run the
    dashboard keeps for one workflow: the one behind a row's
    `scheduledFailures`. The caller names the workflow, never the run. It
    answers once the forge has queued the jobs, not when they finish. The
    rerun keeps the run's id, so one that passes ends the workflow's streak
    of failures.

    `rerun` on a `ScheduledFailure` or a `ScheduledWorkflow` says
    beforehand whether this works. When it says no, the call answers 409 with
    an `ActionError` and the forge is not asked. A connection that lacks the
    permission to rerun is only found out here, as a 403.

    Only for a repository the dashboard tracks.

    Args:
        body (ScheduledRerunRequest):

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
