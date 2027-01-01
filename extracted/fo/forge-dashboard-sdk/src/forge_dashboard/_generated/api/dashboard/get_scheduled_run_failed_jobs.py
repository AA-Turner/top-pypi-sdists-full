from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.forge import Forge
from ...models.scheduled_run_failed_jobs import ScheduledRunFailedJobs
from typing import cast



def _get_kwargs(
    *,
    forge: Forge,
    full_name: str,
    workflow: str,

) -> dict[str, Any]:
    

    

    params: dict[str, Any] = {}

    json_forge = forge.value
    params["forge"] = json_forge

    params["fullName"] = full_name

    params["workflow"] = workflow


    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}


    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/checks/scheduled-run",
        "params": params,
    }


    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | ScheduledRunFailedJobs | None:
    if response.status_code == 200:
        response_200 = ScheduledRunFailedJobs.from_dict(response.json())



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
        response_429 = Error.from_dict(response.json())



        return response_429

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())



        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())



        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | ScheduledRunFailedJobs]:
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
    workflow: str,

) -> Response[Error | ScheduledRunFailedJobs]:
    """ List the failed jobs of a failed scheduled run, on demand

     The failed jobs behind one of a row's `scheduledFailures`, so a client
    can read each one's output through `/api/v1/checks/log`. The run is the
    one the dashboard keeps for the workflow; the caller does not name it.

    On GitHub these are the jobs of the run's newest attempt that failed or
    timed out; on Forgejo, the jobs that failed. A run with none, a run
    whose jobs are gone, a Forgejo with no job list and a run with more
    jobs than can be read answer 200 with an empty list and a `reason`.

    Only for a repository the dashboard tracks for you; any other answers
    404 without asking the forge.

    Args:
        forge (Forge):
        full_name (str):
        workflow (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScheduledRunFailedJobs]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
workflow=workflow,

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
    workflow: str,

) -> Error | ScheduledRunFailedJobs | None:
    """ List the failed jobs of a failed scheduled run, on demand

     The failed jobs behind one of a row's `scheduledFailures`, so a client
    can read each one's output through `/api/v1/checks/log`. The run is the
    one the dashboard keeps for the workflow; the caller does not name it.

    On GitHub these are the jobs of the run's newest attempt that failed or
    timed out; on Forgejo, the jobs that failed. A run with none, a run
    whose jobs are gone, a Forgejo with no job list and a run with more
    jobs than can be read answer 200 with an empty list and a `reason`.

    Only for a repository the dashboard tracks for you; any other answers
    404 without asking the forge.

    Args:
        forge (Forge):
        full_name (str):
        workflow (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScheduledRunFailedJobs
     """


    return sync_detailed(
        client=client,
forge=forge,
full_name=full_name,
workflow=workflow,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    forge: Forge,
    full_name: str,
    workflow: str,

) -> Response[Error | ScheduledRunFailedJobs]:
    """ List the failed jobs of a failed scheduled run, on demand

     The failed jobs behind one of a row's `scheduledFailures`, so a client
    can read each one's output through `/api/v1/checks/log`. The run is the
    one the dashboard keeps for the workflow; the caller does not name it.

    On GitHub these are the jobs of the run's newest attempt that failed or
    timed out; on Forgejo, the jobs that failed. A run with none, a run
    whose jobs are gone, a Forgejo with no job list and a run with more
    jobs than can be read answer 200 with an empty list and a `reason`.

    Only for a repository the dashboard tracks for you; any other answers
    404 without asking the forge.

    Args:
        forge (Forge):
        full_name (str):
        workflow (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScheduledRunFailedJobs]
     """


    kwargs = _get_kwargs(
        forge=forge,
full_name=full_name,
workflow=workflow,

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
    workflow: str,

) -> Error | ScheduledRunFailedJobs | None:
    """ List the failed jobs of a failed scheduled run, on demand

     The failed jobs behind one of a row's `scheduledFailures`, so a client
    can read each one's output through `/api/v1/checks/log`. The run is the
    one the dashboard keeps for the workflow; the caller does not name it.

    On GitHub these are the jobs of the run's newest attempt that failed or
    timed out; on Forgejo, the jobs that failed. A run with none, a run
    whose jobs are gone, a Forgejo with no job list and a run with more
    jobs than can be read answer 200 with an empty list and a `reason`.

    Only for a repository the dashboard tracks for you; any other answers
    404 without asking the forge.

    Args:
        forge (Forge):
        full_name (str):
        workflow (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScheduledRunFailedJobs
     """


    return (await asyncio_detailed(
        client=client,
forge=forge,
full_name=full_name,
workflow=workflow,

    )).parsed
