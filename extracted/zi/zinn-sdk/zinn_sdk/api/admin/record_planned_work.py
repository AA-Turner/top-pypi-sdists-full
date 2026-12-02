from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.planned_work import PlannedWork
from ...models.record_planned_work_body import RecordPlannedWorkBody
from ...types import Response


def _get_kwargs(
    *,
    body: RecordPlannedWorkBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ops/planned-work",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PlannedWork | None:
    if response.status_code == 201:
        response_201 = PlannedWork.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PlannedWork]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordPlannedWorkBody,
) -> Response[Error | PlannedWork]:
    """Record a window of deliberate platform work (a switchover, a drill, a restart).

     docs/961 §2. An error signature in the morning log review whose every line falls inside
    a recorded window (plus 15 minutes' grace) is listed under DURING PLANNED WORK with no
    model call, instead of NEEDS DEVELOPER. A window is at most 12 hours: it records an
    event, never a standing exemption. Audited (`ops.planned_work.recorded`). A write:
    staff with `fleet.manage` only (listing stays `ops.deploys.read`; a reader gets 403 here).

    Args:
        body (RecordPlannedWorkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlannedWork]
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
    client: AuthenticatedClient | Client,
    body: RecordPlannedWorkBody,
) -> Error | PlannedWork | None:
    """Record a window of deliberate platform work (a switchover, a drill, a restart).

     docs/961 §2. An error signature in the morning log review whose every line falls inside
    a recorded window (plus 15 minutes' grace) is listed under DURING PLANNED WORK with no
    model call, instead of NEEDS DEVELOPER. A window is at most 12 hours: it records an
    event, never a standing exemption. Audited (`ops.planned_work.recorded`). A write:
    staff with `fleet.manage` only (listing stays `ops.deploys.read`; a reader gets 403 here).

    Args:
        body (RecordPlannedWorkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlannedWork
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: RecordPlannedWorkBody,
) -> Response[Error | PlannedWork]:
    """Record a window of deliberate platform work (a switchover, a drill, a restart).

     docs/961 §2. An error signature in the morning log review whose every line falls inside
    a recorded window (plus 15 minutes' grace) is listed under DURING PLANNED WORK with no
    model call, instead of NEEDS DEVELOPER. A window is at most 12 hours: it records an
    event, never a standing exemption. Audited (`ops.planned_work.recorded`). A write:
    staff with `fleet.manage` only (listing stays `ops.deploys.read`; a reader gets 403 here).

    Args:
        body (RecordPlannedWorkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlannedWork]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: RecordPlannedWorkBody,
) -> Error | PlannedWork | None:
    """Record a window of deliberate platform work (a switchover, a drill, a restart).

     docs/961 §2. An error signature in the morning log review whose every line falls inside
    a recorded window (plus 15 minutes' grace) is listed under DURING PLANNED WORK with no
    model call, instead of NEEDS DEVELOPER. A window is at most 12 hours: it records an
    event, never a standing exemption. Audited (`ops.planned_work.recorded`). A write:
    staff with `fleet.manage` only (listing stays `ops.deploys.read`; a reader gets 403 here).

    Args:
        body (RecordPlannedWorkBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlannedWork
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
