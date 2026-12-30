# Python internals
from http import HTTPStatus
from typing import Any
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
        "url": "/logs/v1/workspaces/{workspace_id}/job-runs/{job_run_id}/logs".format(
            workspace_id=quote(str(workspace_id), safe=""),
            job_run_id=quote(str(job_run_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ErrorResponse | None:
    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = ErrorResponse.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = ErrorResponse.from_dict(response.json())

        return response_409

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ErrorResponse]:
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
) -> Response[ErrorResponse]:
    """GetWorkspaceRunLogs

    Returns a job run's stored log as newline-delimited JSON (`application/x-ndjson`), one log line
    object per line. The log is served once it is complete, or once the run finished at least 30
    seconds ago, whichever comes first. The `X-Log-Complete` response header says which: `false` means
    lines may be missing or still arriving, so read the log again later for the rest.

    Answers 404 before then, for a run that produced no output, and for an unknown run, and 503 while
    the log store is unavailable. An external run answers 409 with `externally_controlled`: its logs
    stay with its external runner. To follow a running job, use `log-stream`.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse]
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
) -> ErrorResponse | None:
    """GetWorkspaceRunLogs

    Returns a job run's stored log as newline-delimited JSON (`application/x-ndjson`), one log line
    object per line. The log is served once it is complete, or once the run finished at least 30
    seconds ago, whichever comes first. The `X-Log-Complete` response header says which: `false` means
    lines may be missing or still arriving, so read the log again later for the rest.

    Answers 404 before then, for a run that produced no output, and for an unknown run, and 503 while
    the log store is unavailable. An external run answers 409 with `externally_controlled`: its logs
    stay with its external runner. To follow a running job, use `log-stream`.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse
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
) -> Response[ErrorResponse]:
    """GetWorkspaceRunLogs

    Returns a job run's stored log as newline-delimited JSON (`application/x-ndjson`), one log line
    object per line. The log is served once it is complete, or once the run finished at least 30
    seconds ago, whichever comes first. The `X-Log-Complete` response header says which: `false` means
    lines may be missing or still arriving, so read the log again later for the rest.

    Answers 404 before then, for a run that produced no output, and for an unknown run, and 503 while
    the log store is unavailable. An external run answers 409 with `externally_controlled`: its logs
    stay with its external runner. To follow a running job, use `log-stream`.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse]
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
) -> ErrorResponse | None:
    """GetWorkspaceRunLogs

    Returns a job run's stored log as newline-delimited JSON (`application/x-ndjson`), one log line
    object per line. The log is served once it is complete, or once the run finished at least 30
    seconds ago, whichever comes first. The `X-Log-Complete` response header says which: `false` means
    lines may be missing or still arriving, so read the log again later for the rest.

    Answers 404 before then, for a run that produced no output, and for an unknown run, and 503 while
    the log store is unavailable. An external run answers 409 with `externally_controlled`: its logs
    stay with its external runner. To follow a running job, use `log-stream`.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse
    """
    return (
        await asyncio_detailed(
            workspace_id=workspace_id,
            job_run_id=job_run_id,
            client=client,
        )
    ).parsed
