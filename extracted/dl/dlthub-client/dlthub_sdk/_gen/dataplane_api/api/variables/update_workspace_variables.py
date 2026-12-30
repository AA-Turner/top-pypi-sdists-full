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
from ...models.update_workspace_variables_request import UpdateWorkspaceVariablesRequest
from ...models.updated_variables_response import UpdatedVariablesResponse
from ...types import Response


def _get_kwargs(
    workspace_id: UUID,
    *,
    body: UpdateWorkspaceVariablesRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/api/v1/workspaces/{workspace_id}/variables".format(
            workspace_id=quote(str(workspace_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ErrorResponse | UpdatedVariablesResponse | None:
    if response.status_code == 200:
        response_200 = UpdatedVariablesResponse.from_dict(response.json())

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
) -> Response[ErrorResponse | UpdatedVariablesResponse]:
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
    body: UpdateWorkspaceVariablesRequest,
) -> Response[ErrorResponse | UpdatedVariablesResponse]:
    """ChangeWorkspaceVariables

     Create, update and delete variables in one scope, applied atomically. `profile` `null` targets the
    workspace-wide scope. Upserts create or replace by name. Deleting a name that was not set is
    reported as `not_found` rather than failing the request. Results list upserts first, then deletes.
    At most 200 variables per scope (400 `variables_cap_exceeded`). Reserved names are rejected case-
    insensitively (400 `reserved_variable_names`). A concurrent change answers 409
    `variables_scope_locked`; retry. In a run, profile values override workspace-wide values with the
    same name. Only workspace owners can call this.

    Args:
        workspace_id (UUID):
        body (UpdateWorkspaceVariablesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | UpdatedVariablesResponse]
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
    body: UpdateWorkspaceVariablesRequest,
) -> ErrorResponse | UpdatedVariablesResponse | None:
    """ChangeWorkspaceVariables

     Create, update and delete variables in one scope, applied atomically. `profile` `null` targets the
    workspace-wide scope. Upserts create or replace by name. Deleting a name that was not set is
    reported as `not_found` rather than failing the request. Results list upserts first, then deletes.
    At most 200 variables per scope (400 `variables_cap_exceeded`). Reserved names are rejected case-
    insensitively (400 `reserved_variable_names`). A concurrent change answers 409
    `variables_scope_locked`; retry. In a run, profile values override workspace-wide values with the
    same name. Only workspace owners can call this.

    Args:
        workspace_id (UUID):
        body (UpdateWorkspaceVariablesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | UpdatedVariablesResponse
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
    body: UpdateWorkspaceVariablesRequest,
) -> Response[ErrorResponse | UpdatedVariablesResponse]:
    """ChangeWorkspaceVariables

     Create, update and delete variables in one scope, applied atomically. `profile` `null` targets the
    workspace-wide scope. Upserts create or replace by name. Deleting a name that was not set is
    reported as `not_found` rather than failing the request. Results list upserts first, then deletes.
    At most 200 variables per scope (400 `variables_cap_exceeded`). Reserved names are rejected case-
    insensitively (400 `reserved_variable_names`). A concurrent change answers 409
    `variables_scope_locked`; retry. In a run, profile values override workspace-wide values with the
    same name. Only workspace owners can call this.

    Args:
        workspace_id (UUID):
        body (UpdateWorkspaceVariablesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | UpdatedVariablesResponse]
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
    body: UpdateWorkspaceVariablesRequest,
) -> ErrorResponse | UpdatedVariablesResponse | None:
    """ChangeWorkspaceVariables

     Create, update and delete variables in one scope, applied atomically. `profile` `null` targets the
    workspace-wide scope. Upserts create or replace by name. Deleting a name that was not set is
    reported as `not_found` rather than failing the request. Results list upserts first, then deletes.
    At most 200 variables per scope (400 `variables_cap_exceeded`). Reserved names are rejected case-
    insensitively (400 `reserved_variable_names`). A concurrent change answers 409
    `variables_scope_locked`; retry. In a run, profile values override workspace-wide values with the
    same name. Only workspace owners can call this.

    Args:
        workspace_id (UUID):
        body (UpdateWorkspaceVariablesRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | UpdatedVariablesResponse
    """
    return (
        await asyncio_detailed(
            workspace_id=workspace_id,
            client=client,
            body=body,
        )
    ).parsed
