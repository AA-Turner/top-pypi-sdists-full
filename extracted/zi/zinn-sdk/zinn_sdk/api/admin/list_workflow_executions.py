from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.workflow_execution_page import WorkflowExecutionPage
from ...models.workflow_status import WorkflowStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: WorkflowStatus | Unset = UNSET,
    type_: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["type"] = type_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/workflows",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WorkflowExecutionPage | None:
    if response.status_code == 200:
        response_200 = WorkflowExecutionPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | WorkflowExecutionPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: WorkflowStatus | Unset = UNSET,
    type_: str | Unset = UNSET,
) -> Response[Error | WorkflowExecutionPage]:
    """List Temporal workflow executions.

     The staff console's durable-execution view: what is running, what failed, and why. Projected from
    Temporal's Visibility API, so it reflects the workflow engine rather than a database mirror of it.
    Staff only (a member of the platform staff org) plus `platform.observability.read`.

    Read-only by design — terminating or resetting a run goes through the engine's own operations, so
    this surface offers no destructive control to mis-fire.

    `attempt` and `error` are not carried by Visibility records. They are filled in only where they can
    differ from their default: `attempt` for **running** runs (a closed run is not currently retrying,
    so `1` is its true current attempt), and `error` for **failed / terminated / timed-out** runs, from
    a single close-event history fetch. Both degrade to their default with a logged warning rather than
    failing the page.

    Responds `503` when Temporal is not configured for this engine. An empty page and an unreachable
    workflow engine are different facts and never look the same.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (WorkflowStatus | Unset): A Temporal execution's lifecycle state.
        type_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkflowExecutionPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        type_=type_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: WorkflowStatus | Unset = UNSET,
    type_: str | Unset = UNSET,
) -> Error | WorkflowExecutionPage | None:
    """List Temporal workflow executions.

     The staff console's durable-execution view: what is running, what failed, and why. Projected from
    Temporal's Visibility API, so it reflects the workflow engine rather than a database mirror of it.
    Staff only (a member of the platform staff org) plus `platform.observability.read`.

    Read-only by design — terminating or resetting a run goes through the engine's own operations, so
    this surface offers no destructive control to mis-fire.

    `attempt` and `error` are not carried by Visibility records. They are filled in only where they can
    differ from their default: `attempt` for **running** runs (a closed run is not currently retrying,
    so `1` is its true current attempt), and `error` for **failed / terminated / timed-out** runs, from
    a single close-event history fetch. Both degrade to their default with a logged warning rather than
    failing the page.

    Responds `503` when Temporal is not configured for this engine. An empty page and an unreachable
    workflow engine are different facts and never look the same.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (WorkflowStatus | Unset): A Temporal execution's lifecycle state.
        type_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkflowExecutionPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        status=status,
        type_=type_,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: WorkflowStatus | Unset = UNSET,
    type_: str | Unset = UNSET,
) -> Response[Error | WorkflowExecutionPage]:
    """List Temporal workflow executions.

     The staff console's durable-execution view: what is running, what failed, and why. Projected from
    Temporal's Visibility API, so it reflects the workflow engine rather than a database mirror of it.
    Staff only (a member of the platform staff org) plus `platform.observability.read`.

    Read-only by design — terminating or resetting a run goes through the engine's own operations, so
    this surface offers no destructive control to mis-fire.

    `attempt` and `error` are not carried by Visibility records. They are filled in only where they can
    differ from their default: `attempt` for **running** runs (a closed run is not currently retrying,
    so `1` is its true current attempt), and `error` for **failed / terminated / timed-out** runs, from
    a single close-event history fetch. Both degrade to their default with a logged warning rather than
    failing the page.

    Responds `503` when Temporal is not configured for this engine. An empty page and an unreachable
    workflow engine are different facts and never look the same.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (WorkflowStatus | Unset): A Temporal execution's lifecycle state.
        type_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WorkflowExecutionPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        type_=type_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: WorkflowStatus | Unset = UNSET,
    type_: str | Unset = UNSET,
) -> Error | WorkflowExecutionPage | None:
    """List Temporal workflow executions.

     The staff console's durable-execution view: what is running, what failed, and why. Projected from
    Temporal's Visibility API, so it reflects the workflow engine rather than a database mirror of it.
    Staff only (a member of the platform staff org) plus `platform.observability.read`.

    Read-only by design — terminating or resetting a run goes through the engine's own operations, so
    this surface offers no destructive control to mis-fire.

    `attempt` and `error` are not carried by Visibility records. They are filled in only where they can
    differ from their default: `attempt` for **running** runs (a closed run is not currently retrying,
    so `1` is its true current attempt), and `error` for **failed / terminated / timed-out** runs, from
    a single close-event history fetch. Both degrade to their default with a logged warning rather than
    failing the page.

    Responds `503` when Temporal is not configured for this engine. An empty page and an unreachable
    workflow engine are different facts and never look the same.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (WorkflowStatus | Unset): A Temporal execution's lifecycle state.
        type_ (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WorkflowExecutionPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            status=status,
            type_=type_,
        )
    ).parsed
