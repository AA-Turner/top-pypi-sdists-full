from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_external_job_run_request import CreateExternalJobRunRequest
from ...models.error_response import ErrorResponse
from ...models.external_job_run_response import ExternalJobRunResponse
from ...types import Response


def _get_kwargs(
    workspace_id: UUID,
    *,
    body: CreateExternalJobRunRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/workspaces/{workspace_id}/external-job-runs".format(
            workspace_id=quote(str(workspace_id), safe=""),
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

    if response.status_code == 201:
        response_201 = ExternalJobRunResponse.from_dict(response.json())

        return response_201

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
) -> Response[ErrorResponse | ExternalJobRunResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateExternalJobRunRequest,
) -> Response[ErrorResponse | ExternalJobRunResponse]:
    """CreateExternalJobRun

    Preview: may change before it joins the public API.

    Reports that an external runner is about to run an externally controlled job. Records the run
    (201) and answers its bootstrap; a repeat with the same `external_id` answers that run (200).
    A repeat of a live run answers a fresh bootstrap whose tokens are minted anew, so 200 means the
    run was already started: a bridge that runs our runner on it again runs the job twice.
    An `external_id` that names a run of another job answers 409.

    A declined start answers 409 with the manual start's codes and stores no run. 404 for an
    unknown `job_ref`, 400 for a job that is archived or not externally controlled or a runner too
    old for dltHub (`runner_too_old`), 409 with `run_ended` when the run ended meanwhile, and 500
    when the data plane can't start it: the run stays recorded, and a retried report starts it.

    Requires `manage_external_runs`: the owner of the workspace's organization.

    Args:
        workspace_id (UUID):
        body (CreateExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ExternalJobRunResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateExternalJobRunRequest,
) -> ErrorResponse | ExternalJobRunResponse | None:
    """CreateExternalJobRun

    Preview: may change before it joins the public API.

    Reports that an external runner is about to run an externally controlled job. Records the run
    (201) and answers its bootstrap; a repeat with the same `external_id` answers that run (200).
    A repeat of a live run answers a fresh bootstrap whose tokens are minted anew, so 200 means the
    run was already started: a bridge that runs our runner on it again runs the job twice.
    An `external_id` that names a run of another job answers 409.

    A declined start answers 409 with the manual start's codes and stores no run. 404 for an
    unknown `job_ref`, 400 for a job that is archived or not externally controlled or a runner too
    old for dltHub (`runner_too_old`), 409 with `run_ended` when the run ended meanwhile, and 500
    when the data plane can't start it: the run stays recorded, and a retried report starts it.

    Requires `manage_external_runs`: the owner of the workspace's organization.

    Args:
        workspace_id (UUID):
        body (CreateExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ExternalJobRunResponse
    """
    return sync_detailed(
        workspace_id=workspace_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateExternalJobRunRequest,
) -> Response[ErrorResponse | ExternalJobRunResponse]:
    """CreateExternalJobRun

    Preview: may change before it joins the public API.

    Reports that an external runner is about to run an externally controlled job. Records the run
    (201) and answers its bootstrap; a repeat with the same `external_id` answers that run (200).
    A repeat of a live run answers a fresh bootstrap whose tokens are minted anew, so 200 means the
    run was already started: a bridge that runs our runner on it again runs the job twice.
    An `external_id` that names a run of another job answers 409.

    A declined start answers 409 with the manual start's codes and stores no run. 404 for an
    unknown `job_ref`, 400 for a job that is archived or not externally controlled or a runner too
    old for dltHub (`runner_too_old`), 409 with `run_ended` when the run ended meanwhile, and 500
    when the data plane can't start it: the run stays recorded, and a retried report starts it.

    Requires `manage_external_runs`: the owner of the workspace's organization.

    Args:
        workspace_id (UUID):
        body (CreateExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ExternalJobRunResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CreateExternalJobRunRequest,
) -> ErrorResponse | ExternalJobRunResponse | None:
    """CreateExternalJobRun

    Preview: may change before it joins the public API.

    Reports that an external runner is about to run an externally controlled job. Records the run
    (201) and answers its bootstrap; a repeat with the same `external_id` answers that run (200).
    A repeat of a live run answers a fresh bootstrap whose tokens are minted anew, so 200 means the
    run was already started: a bridge that runs our runner on it again runs the job twice.
    An `external_id` that names a run of another job answers 409.

    A declined start answers 409 with the manual start's codes and stores no run. 404 for an
    unknown `job_ref`, 400 for a job that is archived or not externally controlled or a runner too
    old for dltHub (`runner_too_old`), 409 with `run_ended` when the run ended meanwhile, and 500
    when the data plane can't start it: the run stays recorded, and a retried report starts it.

    Requires `manage_external_runs`: the owner of the workspace's organization.

    Args:
        workspace_id (UUID):
        body (CreateExternalJobRunRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ExternalJobRunResponse
    """
    return (
        await asyncio_detailed(
            workspace_id=workspace_id,
            client=client,
            body=body,
        )
    ).parsed
