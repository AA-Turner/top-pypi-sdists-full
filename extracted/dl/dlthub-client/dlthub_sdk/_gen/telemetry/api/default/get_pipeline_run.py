# Python internals
from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

# Other libraries
import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.detailed_pipeline_run_response import DetailedPipelineRunResponse
from ...models.error_response import ErrorResponse
from ...types import Response


def _get_kwargs(
    workspace_id: UUID,
    pipeline_run_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/telemetry/v1/workspaces/{workspace_id}/pipeline-runs/{pipeline_run_id}".format(
            workspace_id=quote(str(workspace_id), safe=""),
            pipeline_run_id=quote(str(pipeline_run_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DetailedPipelineRunResponse | ErrorResponse | None:
    if response.status_code == 200:
        response_200 = DetailedPipelineRunResponse.from_dict(response.json())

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
) -> Response[DetailedPipelineRunResponse | ErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    workspace_id: UUID,
    pipeline_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DetailedPipelineRunResponse | ErrorResponse]:
    """GetPipelineRun

    One pipeline run (one dlt `pipeline.run()`), looked up by its `id`, with its per-table and
    per-resource metrics and its load packages. Answers 404 when it is not in the workspace.

    Args:
        workspace_id (UUID):
        pipeline_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DetailedPipelineRunResponse | ErrorResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        pipeline_run_id=pipeline_run_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    workspace_id: UUID,
    pipeline_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DetailedPipelineRunResponse | ErrorResponse | None:
    """GetPipelineRun

    One pipeline run (one dlt `pipeline.run()`), looked up by its `id`, with its per-table and
    per-resource metrics and its load packages. Answers 404 when it is not in the workspace.

    Args:
        workspace_id (UUID):
        pipeline_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DetailedPipelineRunResponse | ErrorResponse
    """
    return sync_detailed(
        workspace_id=workspace_id,
        pipeline_run_id=pipeline_run_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    workspace_id: UUID,
    pipeline_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DetailedPipelineRunResponse | ErrorResponse]:
    """GetPipelineRun

    One pipeline run (one dlt `pipeline.run()`), looked up by its `id`, with its per-table and
    per-resource metrics and its load packages. Answers 404 when it is not in the workspace.

    Args:
        workspace_id (UUID):
        pipeline_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DetailedPipelineRunResponse | ErrorResponse]
    """
    kwargs = _get_kwargs(
        workspace_id=workspace_id,
        pipeline_run_id=pipeline_run_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    workspace_id: UUID,
    pipeline_run_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DetailedPipelineRunResponse | ErrorResponse | None:
    """GetPipelineRun

    One pipeline run (one dlt `pipeline.run()`), looked up by its `id`, with its per-table and
    per-resource metrics and its load packages. Answers 404 when it is not in the workspace.

    Args:
        workspace_id (UUID):
        pipeline_run_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DetailedPipelineRunResponse | ErrorResponse
    """
    return (
        await asyncio_detailed(
            workspace_id=workspace_id,
            pipeline_run_id=pipeline_run_id,
            client=client,
        )
    ).parsed
