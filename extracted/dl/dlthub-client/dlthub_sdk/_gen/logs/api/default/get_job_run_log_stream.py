# Python internals
from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

# Other libraries
import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...types import Response


def _get_kwargs(
    workspace_id: UUID,
    job_run_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/logs/v1/workspaces/{workspace_id}/job-runs/{job_run_id}/log-stream".format(
            workspace_id=quote(str(workspace_id), safe=""),
            job_run_id=quote(str(job_run_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = cast(Any, response.text)
        return response_200

    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace_id: UUID,
    job_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | ErrorResponse]:
    """StreamWorkspaceRunLogs

    Follows a job run's log as server-sent events (`text/event-stream`), starting from the
    beginning of the run. Each event's `data` is JSON:

    - `log`: one log line object.
    - `gap`: lines the stream waited about 2 seconds for and moved past, as
      `{"stage": "run", "seq": 12, "last_seq": 15}`: the first and last missing positions in the
      stage. Positions count every line the stage wrote from 0, including lines the log does not
      show, so they differ from `line_num`. `last_seq` is `null` when the stage's missing tail has
      no known end. The lines may still arrive: once the run finished, `logs`
      returns them.
    - `end`: the last event, `{"complete": true}` when the whole log was sent, or
      `{"complete": false}` when the run finished without it.
    - `error`: `{"error": "..."}`, which also ends the stream, for example `Run unavailable` when no
      run is found within about 60 seconds, or that the run is externally controlled, whose logs stay
      with its external runner. Unknown run ids therefore return 200 followed by an
      `error` event, not 404.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ErrorResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        job_run_id=job_run_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace_id: UUID,
    job_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | ErrorResponse | None:
    """StreamWorkspaceRunLogs

    Follows a job run's log as server-sent events (`text/event-stream`), starting from the
    beginning of the run. Each event's `data` is JSON:

    - `log`: one log line object.
    - `gap`: lines the stream waited about 2 seconds for and moved past, as
      `{"stage": "run", "seq": 12, "last_seq": 15}`: the first and last missing positions in the
      stage. Positions count every line the stage wrote from 0, including lines the log does not
      show, so they differ from `line_num`. `last_seq` is `null` when the stage's missing tail has
      no known end. The lines may still arrive: once the run finished, `logs`
      returns them.
    - `end`: the last event, `{"complete": true}` when the whole log was sent, or
      `{"complete": false}` when the run finished without it.
    - `error`: `{"error": "..."}`, which also ends the stream, for example `Run unavailable` when no
      run is found within about 60 seconds, or that the run is externally controlled, whose logs stay
      with its external runner. Unknown run ids therefore return 200 followed by an
      `error` event, not 404.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ErrorResponse
    """
    return sync_detailed(
        workspace_id=workspace_id,
        job_run_id=job_run_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    workspace_id: UUID,
    job_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | ErrorResponse]:
    """StreamWorkspaceRunLogs

    Follows a job run's log as server-sent events (`text/event-stream`), starting from the
    beginning of the run. Each event's `data` is JSON:

    - `log`: one log line object.
    - `gap`: lines the stream waited about 2 seconds for and moved past, as
      `{"stage": "run", "seq": 12, "last_seq": 15}`: the first and last missing positions in the
      stage. Positions count every line the stage wrote from 0, including lines the log does not
      show, so they differ from `line_num`. `last_seq` is `null` when the stage's missing tail has
      no known end. The lines may still arrive: once the run finished, `logs`
      returns them.
    - `end`: the last event, `{"complete": true}` when the whole log was sent, or
      `{"complete": false}` when the run finished without it.
    - `error`: `{"error": "..."}`, which also ends the stream, for example `Run unavailable` when no
      run is found within about 60 seconds, or that the run is externally controlled, whose logs stay
      with its external runner. Unknown run ids therefore return 200 followed by an
      `error` event, not 404.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ErrorResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        job_run_id=job_run_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace_id: UUID,
    job_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | ErrorResponse | None:
    """StreamWorkspaceRunLogs

    Follows a job run's log as server-sent events (`text/event-stream`), starting from the
    beginning of the run. Each event's `data` is JSON:

    - `log`: one log line object.
    - `gap`: lines the stream waited about 2 seconds for and moved past, as
      `{"stage": "run", "seq": 12, "last_seq": 15}`: the first and last missing positions in the
      stage. Positions count every line the stage wrote from 0, including lines the log does not
      show, so they differ from `line_num`. `last_seq` is `null` when the stage's missing tail has
      no known end. The lines may still arrive: once the run finished, `logs`
      returns them.
    - `end`: the last event, `{"complete": true}` when the whole log was sent, or
      `{"complete": false}` when the run finished without it.
    - `error`: `{"error": "..."}`, which also ends the stream, for example `Run unavailable` when no
      run is found within about 60 seconds, or that the run is externally controlled, whose logs stay
      with its external runner. Unknown run ids therefore return 200 followed by an
      `error` event, not 404.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ErrorResponse
    """
    return (
        await asyncio_detailed(
            workspace_id=workspace_id,
            job_run_id=job_run_id,
            client=client,
        )
    ).parsed
