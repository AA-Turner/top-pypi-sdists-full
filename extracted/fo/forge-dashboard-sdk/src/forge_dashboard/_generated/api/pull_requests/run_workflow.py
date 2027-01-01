from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.action_error import ActionError
from ...models.error import Error
from ...models.run_workflow_request import RunWorkflowRequest
from typing import cast



def _get_kwargs(
    *,
    body: RunWorkflowRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/workflows/run",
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

    if response.status_code == 409:
        response_409 = ActionError.from_dict(response.json())



        return response_409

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
    body: RunWorkflowRequest,

) -> Response[ActionError | Any | Error]:
    """ Run a workflow by hand, on the signed-in user's behalf

     Asks the forge to run a workflow that has a `workflow_dispatch` trigger
    on a branch or tag. It answers once the forge has accepted, not when the
    run has started. The server then reads again what the repository shows
    as running, so a run on the default branch or on a pull request's
    branch reaches the board. A run on any other branch isn't on the board.

    The forge checks the ref and the inputs, and its own words come back as
    `message` when it refuses. It is never queued for a rate-limit reset,
    since the branch may have moved by then.

    Args:
        body (RunWorkflowRequest):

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
    body: RunWorkflowRequest,

) -> ActionError | Any | Error | None:
    """ Run a workflow by hand, on the signed-in user's behalf

     Asks the forge to run a workflow that has a `workflow_dispatch` trigger
    on a branch or tag. It answers once the forge has accepted, not when the
    run has started. The server then reads again what the repository shows
    as running, so a run on the default branch or on a pull request's
    branch reaches the board. A run on any other branch isn't on the board.

    The forge checks the ref and the inputs, and its own words come back as
    `message` when it refuses. It is never queued for a rate-limit reset,
    since the branch may have moved by then.

    Args:
        body (RunWorkflowRequest):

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
    body: RunWorkflowRequest,

) -> Response[ActionError | Any | Error]:
    """ Run a workflow by hand, on the signed-in user's behalf

     Asks the forge to run a workflow that has a `workflow_dispatch` trigger
    on a branch or tag. It answers once the forge has accepted, not when the
    run has started. The server then reads again what the repository shows
    as running, so a run on the default branch or on a pull request's
    branch reaches the board. A run on any other branch isn't on the board.

    The forge checks the ref and the inputs, and its own words come back as
    `message` when it refuses. It is never queued for a rate-limit reset,
    since the branch may have moved by then.

    Args:
        body (RunWorkflowRequest):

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
    body: RunWorkflowRequest,

) -> ActionError | Any | Error | None:
    """ Run a workflow by hand, on the signed-in user's behalf

     Asks the forge to run a workflow that has a `workflow_dispatch` trigger
    on a branch or tag. It answers once the forge has accepted, not when the
    run has started. The server then reads again what the repository shows
    as running, so a run on the default branch or on a pull request's
    branch reaches the board. A run on any other branch isn't on the board.

    The forge checks the ref and the inputs, and its own words come back as
    `message` when it refuses. It is never queued for a rate-limit reset,
    since the branch may have moved by then.

    Args:
        body (RunWorkflowRequest):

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
