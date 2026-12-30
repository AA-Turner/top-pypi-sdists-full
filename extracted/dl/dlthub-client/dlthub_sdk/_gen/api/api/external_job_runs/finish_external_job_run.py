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
from ...models.external_job_run_response import ExternalJobRunResponse
from ...models.finish_external_job_run_request import FinishExternalJobRunRequest
from ...types import Response


def _get_kwargs(
    workspace_id: UUID,
    job_run_id: UUID,
    *,
    body: FinishExternalJobRunRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/workspaces/{workspace_id}/external-job-runs/{job_run_id}/-finish".format(
            workspace_id=quote(str(workspace_id), safe=""),
            job_run_id=quote(str(job_run_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ErrorResponse | ExternalJobRunResponse | None:
    if response.status_code == 200:
        response_200 = ExternalJobRunResponse.from_dict(response.json())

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

    if response.status_code == 404:
        response_404 = ErrorResponse.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ErrorResponse | ExternalJobRunResponse]:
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
    body: FinishExternalJobRunRequest,
) -> Response[ErrorResponse | ExternalJobRunResponse]:
    """FinishExternalJobRun

    Preview: may change before it joins the public API.

    Reports how an external run ended and when it ran: its duration is the time from `started_at`,
    or from its start report without one, to `finished_at`. Merges `external_details` into the
    start's (16 KB at most) and ends the run with `status`, with `exit_reason`, or the exit reason
    that `exit_code` gives; a completed run has no exit reason. A run that already ended, e.g.
    cancelled by its timeout, keeps its status and still takes the details and the times.

    404 for an unknown run, 400 for a run that is not external or details over the limit, 500 when
    the end can't be applied, which a retried report may fix.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):
        body (FinishExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ExternalJobRunResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        job_run_id=job_run_id,
        body=body,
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
    body: FinishExternalJobRunRequest,
) -> ErrorResponse | ExternalJobRunResponse | None:
    """FinishExternalJobRun

    Preview: may change before it joins the public API.

    Reports how an external run ended and when it ran: its duration is the time from `started_at`,
    or from its start report without one, to `finished_at`. Merges `external_details` into the
    start's (16 KB at most) and ends the run with `status`, with `exit_reason`, or the exit reason
    that `exit_code` gives; a completed run has no exit reason. A run that already ended, e.g.
    cancelled by its timeout, keeps its status and still takes the details and the times.

    404 for an unknown run, 400 for a run that is not external or details over the limit, 500 when
    the end can't be applied, which a retried report may fix.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):
        body (FinishExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ExternalJobRunResponse
    """
    return sync_detailed(
        workspace_id=workspace_id,
        job_run_id=job_run_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    workspace_id: UUID,
    job_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FinishExternalJobRunRequest,
) -> Response[ErrorResponse | ExternalJobRunResponse]:
    """FinishExternalJobRun

    Preview: may change before it joins the public API.

    Reports how an external run ended and when it ran: its duration is the time from `started_at`,
    or from its start report without one, to `finished_at`. Merges `external_details` into the
    start's (16 KB at most) and ends the run with `status`, with `exit_reason`, or the exit reason
    that `exit_code` gives; a completed run has no exit reason. A run that already ended, e.g.
    cancelled by its timeout, keeps its status and still takes the details and the times.

    404 for an unknown run, 400 for a run that is not external or details over the limit, 500 when
    the end can't be applied, which a retried report may fix.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):
        body (FinishExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ExternalJobRunResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        job_run_id=job_run_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace_id: UUID,
    job_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: FinishExternalJobRunRequest,
) -> ErrorResponse | ExternalJobRunResponse | None:
    """FinishExternalJobRun

    Preview: may change before it joins the public API.

    Reports how an external run ended and when it ran: its duration is the time from `started_at`,
    or from its start report without one, to `finished_at`. Merges `external_details` into the
    start's (16 KB at most) and ends the run with `status`, with `exit_reason`, or the exit reason
    that `exit_code` gives; a completed run has no exit reason. A run that already ended, e.g.
    cancelled by its timeout, keeps its status and still takes the details and the times.

    404 for an unknown run, 400 for a run that is not external or details over the limit, 500 when
    the end can't be applied, which a retried report may fix.

    Args:
        workspace_id (UUID):
        job_run_id (UUID):
        body (FinishExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ExternalJobRunResponse
    """
    return (
        await asyncio_detailed(
            workspace_id=workspace_id,
            job_run_id=job_run_id,
            client=client,
            body=body,
        )
    ).parsed
