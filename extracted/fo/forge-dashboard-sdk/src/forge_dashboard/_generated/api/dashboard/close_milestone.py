from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.action_error import ActionError
from ...models.error import Error
from ...models.milestone_action_request import MilestoneActionRequest
from typing import cast



def _get_kwargs(
    *,
    body: MilestoneActionRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/milestones/close",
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
        response_404 = ActionError.from_dict(response.json())



        return response_404

    if response.status_code == 429:
        response_429 = ActionError.from_dict(response.json())



        return response_429

    if response.status_code == 502:
        response_502 = ActionError.from_dict(response.json())



        return response_502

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
    body: MilestoneActionRequest,

) -> Response[ActionError | Any | Error]:
    """ Close one milestone, on the signed-in user's behalf

     Closes the named milestone on the forge. Only its state changes: the title,
    description and due date stay. Its open issues stay open and stay in the
    milestone, so a caller that wants to warn first reads `openCount` from
    `GET /api/v1/milestones`. Closing one that is already closed is not refused.

    Once the forge accepts, the milestones list shows the new state at once and
    the change is pushed to open pages.

    It needs write access: on GitHub the Issues or Pull requests permission set
    to Read and write, on Forgejo the `write:issue` scope. Without it this
    answers 403 with an `ActionError` whose `code` is `permission` and whose
    `message` names what to add.

    Args:
        body (MilestoneActionRequest): Which milestone to act on.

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
    body: MilestoneActionRequest,

) -> ActionError | Any | Error | None:
    """ Close one milestone, on the signed-in user's behalf

     Closes the named milestone on the forge. Only its state changes: the title,
    description and due date stay. Its open issues stay open and stay in the
    milestone, so a caller that wants to warn first reads `openCount` from
    `GET /api/v1/milestones`. Closing one that is already closed is not refused.

    Once the forge accepts, the milestones list shows the new state at once and
    the change is pushed to open pages.

    It needs write access: on GitHub the Issues or Pull requests permission set
    to Read and write, on Forgejo the `write:issue` scope. Without it this
    answers 403 with an `ActionError` whose `code` is `permission` and whose
    `message` names what to add.

    Args:
        body (MilestoneActionRequest): Which milestone to act on.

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
    body: MilestoneActionRequest,

) -> Response[ActionError | Any | Error]:
    """ Close one milestone, on the signed-in user's behalf

     Closes the named milestone on the forge. Only its state changes: the title,
    description and due date stay. Its open issues stay open and stay in the
    milestone, so a caller that wants to warn first reads `openCount` from
    `GET /api/v1/milestones`. Closing one that is already closed is not refused.

    Once the forge accepts, the milestones list shows the new state at once and
    the change is pushed to open pages.

    It needs write access: on GitHub the Issues or Pull requests permission set
    to Read and write, on Forgejo the `write:issue` scope. Without it this
    answers 403 with an `ActionError` whose `code` is `permission` and whose
    `message` names what to add.

    Args:
        body (MilestoneActionRequest): Which milestone to act on.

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
    body: MilestoneActionRequest,

) -> ActionError | Any | Error | None:
    """ Close one milestone, on the signed-in user's behalf

     Closes the named milestone on the forge. Only its state changes: the title,
    description and due date stay. Its open issues stay open and stay in the
    milestone, so a caller that wants to warn first reads `openCount` from
    `GET /api/v1/milestones`. Closing one that is already closed is not refused.

    Once the forge accepts, the milestones list shows the new state at once and
    the change is pushed to open pages.

    It needs write access: on GitHub the Issues or Pull requests permission set
    to Read and write, on Forgejo the `write:issue` scope. Without it this
    answers 403 with an `ActionError` whose `code` is `permission` and whose
    `message` names what to add.

    Args:
        body (MilestoneActionRequest): Which milestone to act on.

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
