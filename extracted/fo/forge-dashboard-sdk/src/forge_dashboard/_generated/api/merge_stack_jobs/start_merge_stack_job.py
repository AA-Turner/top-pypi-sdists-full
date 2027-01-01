from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.action_error import ActionError
from ...models.error import Error
from ...models.merge_stack_job import MergeStackJob
from ...models.merge_stack_job_request import MergeStackJobRequest
from typing import cast



def _get_kwargs(
    *,
    body: MergeStackJobRequest,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}


    

    

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/merge-stack-jobs",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> ActionError | Error | Error | MergeStackJob | None:
    if response.status_code == 202:
        response_202 = MergeStackJob.from_dict(response.json())



        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())



        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())



        return response_404

    if response.status_code == 409:
        def _parse_response_409(data: object) -> ActionError | Error:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_409_type_0 = ActionError.from_dict(data)



                return response_409_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            response_409_type_1 = Error.from_dict(data)



            return response_409_type_1

        response_409 = _parse_response_409(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[ActionError | Error | Error | MergeStackJob]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: MergeStackJobRequest,

) -> Response[ActionError | Error | Error | MergeStackJob]:
    """ Merge a stack of pull requests, bottom first

     Stores a job and answers at once; the server then merges the members
    one at a time, bottom first, and after each merge points the next
    member at the base branch. It waits for a member's checks, and stops
    and says where when one fails, conflicts or is refused by the forge.
    Read its progress with `GET /api/v1/merge-stack-jobs/{id}`.

    `members` must be the whole of one stack as the board shows it
    (`PullRequest.stack.members`), bottom first. A child with auto-merge
    armed is refused with 409 `not_mergeable` and nothing is stored, where
    the board knows it (`autoMergeEnabled` is set). Where it doesn't, the
    job's own check before it merges that child is the backstop and ends
    the job as `refused`. The job never turns auto-merge off. A stack with
    a live job answers 409 too, and a forge the dashboard doesn't know 400.

    Args:
        body (MergeStackJobRequest): Which stack to merge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Error | Error | MergeStackJob]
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
    body: MergeStackJobRequest,

) -> ActionError | Error | Error | MergeStackJob | None:
    """ Merge a stack of pull requests, bottom first

     Stores a job and answers at once; the server then merges the members
    one at a time, bottom first, and after each merge points the next
    member at the base branch. It waits for a member's checks, and stops
    and says where when one fails, conflicts or is refused by the forge.
    Read its progress with `GET /api/v1/merge-stack-jobs/{id}`.

    `members` must be the whole of one stack as the board shows it
    (`PullRequest.stack.members`), bottom first. A child with auto-merge
    armed is refused with 409 `not_mergeable` and nothing is stored, where
    the board knows it (`autoMergeEnabled` is set). Where it doesn't, the
    job's own check before it merges that child is the backstop and ends
    the job as `refused`. The job never turns auto-merge off. A stack with
    a live job answers 409 too, and a forge the dashboard doesn't know 400.

    Args:
        body (MergeStackJobRequest): Which stack to merge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Error | Error | MergeStackJob
     """


    return sync_detailed(
        client=client,
body=body,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: MergeStackJobRequest,

) -> Response[ActionError | Error | Error | MergeStackJob]:
    """ Merge a stack of pull requests, bottom first

     Stores a job and answers at once; the server then merges the members
    one at a time, bottom first, and after each merge points the next
    member at the base branch. It waits for a member's checks, and stops
    and says where when one fails, conflicts or is refused by the forge.
    Read its progress with `GET /api/v1/merge-stack-jobs/{id}`.

    `members` must be the whole of one stack as the board shows it
    (`PullRequest.stack.members`), bottom first. A child with auto-merge
    armed is refused with 409 `not_mergeable` and nothing is stored, where
    the board knows it (`autoMergeEnabled` is set). Where it doesn't, the
    job's own check before it merges that child is the backstop and ends
    the job as `refused`. The job never turns auto-merge off. A stack with
    a live job answers 409 too, and a forge the dashboard doesn't know 400.

    Args:
        body (MergeStackJobRequest): Which stack to merge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ActionError | Error | Error | MergeStackJob]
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
    body: MergeStackJobRequest,

) -> ActionError | Error | Error | MergeStackJob | None:
    """ Merge a stack of pull requests, bottom first

     Stores a job and answers at once; the server then merges the members
    one at a time, bottom first, and after each merge points the next
    member at the base branch. It waits for a member's checks, and stops
    and says where when one fails, conflicts or is refused by the forge.
    Read its progress with `GET /api/v1/merge-stack-jobs/{id}`.

    `members` must be the whole of one stack as the board shows it
    (`PullRequest.stack.members`), bottom first. A child with auto-merge
    armed is refused with 409 `not_mergeable` and nothing is stored, where
    the board knows it (`autoMergeEnabled` is set). Where it doesn't, the
    job's own check before it merges that child is the backstop and ends
    the job as `refused`. The job never turns auto-merge off. A stack with
    a live job answers 409 too, and a forge the dashboard doesn't know 400.

    Args:
        body (MergeStackJobRequest): Which stack to merge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ActionError | Error | Error | MergeStackJob
     """


    return (await asyncio_detailed(
        client=client,
body=body,

    )).parsed
