from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ...client import AuthenticatedClient, Client
from ...types import Response, UNSET
from ... import errors

from ...models.error import Error
from ...models.scheduled_workflows import ScheduledWorkflows
from ...types import UNSET, Unset
from typing import cast



def _get_kwargs(
    *,
    x_background_read: str | Unset = UNSET,

) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_background_read, Unset):
        headers["X-Background-Read"] = x_background_read



    

    

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/scheduled-workflows",
    }


    _kwargs["headers"] = headers
    return _kwargs



def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Error | ScheduledWorkflows | None:
    if response.status_code == 200:
        response_200 = ScheduledWorkflows.from_dict(response.json())



        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())



        return response_401

    if response.status_code == 500:
        response_500 = Error.from_dict(response.json())



        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[Error | ScheduledWorkflows]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    x_background_read: str | Unset = UNSET,

) -> Response[Error | ScheduledWorkflows]:
    """ List every scheduled workflow with its last and next run

     Every workflow with a schedule on the default branch of a tracked
    repository, on both forges, with or without a webhook. A repository
    ignored for pull requests, or no longer tracked, is left out.

    The server collects this in the background, within each forge's request
    budget, so this request reads no repository from a forge. A GitHub App
    installation's permissions may be asked for, to fill `runByHand`. A
    read carrying `X-Background-Read` asks for none, and says a run by
    hand is available without that check. A workflow that was deleted
    drops out on the next read. A repository with no scheduled workflow is
    not listed again until its default branch moves, or after an hour where
    the forge doesn't say which commit that is.

    `nextRunAt` is worked out from the cron lines. Neither forge gives it,
    and a forge may start a run late or skip it.

    On Forgejo the last run is looked for among the workflow's newest 150
    runs. An older one is reported as `outOfReach`.

    Args:
        x_background_read (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScheduledWorkflows]
     """


    kwargs = _get_kwargs(
        x_background_read=x_background_read,

    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)

def sync(
    *,
    client: AuthenticatedClient,
    x_background_read: str | Unset = UNSET,

) -> Error | ScheduledWorkflows | None:
    """ List every scheduled workflow with its last and next run

     Every workflow with a schedule on the default branch of a tracked
    repository, on both forges, with or without a webhook. A repository
    ignored for pull requests, or no longer tracked, is left out.

    The server collects this in the background, within each forge's request
    budget, so this request reads no repository from a forge. A GitHub App
    installation's permissions may be asked for, to fill `runByHand`. A
    read carrying `X-Background-Read` asks for none, and says a run by
    hand is available without that check. A workflow that was deleted
    drops out on the next read. A repository with no scheduled workflow is
    not listed again until its default branch moves, or after an hour where
    the forge doesn't say which commit that is.

    `nextRunAt` is worked out from the cron lines. Neither forge gives it,
    and a forge may start a run late or skip it.

    On Forgejo the last run is looked for among the workflow's newest 150
    runs. An older one is reported as `outOfReach`.

    Args:
        x_background_read (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScheduledWorkflows
     """


    return sync_detailed(
        client=client,
x_background_read=x_background_read,

    ).parsed

async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    x_background_read: str | Unset = UNSET,

) -> Response[Error | ScheduledWorkflows]:
    """ List every scheduled workflow with its last and next run

     Every workflow with a schedule on the default branch of a tracked
    repository, on both forges, with or without a webhook. A repository
    ignored for pull requests, or no longer tracked, is left out.

    The server collects this in the background, within each forge's request
    budget, so this request reads no repository from a forge. A GitHub App
    installation's permissions may be asked for, to fill `runByHand`. A
    read carrying `X-Background-Read` asks for none, and says a run by
    hand is available without that check. A workflow that was deleted
    drops out on the next read. A repository with no scheduled workflow is
    not listed again until its default branch moves, or after an hour where
    the forge doesn't say which commit that is.

    `nextRunAt` is worked out from the cron lines. Neither forge gives it,
    and a forge may start a run late or skip it.

    On Forgejo the last run is looked for among the workflow's newest 150
    runs. An older one is reported as `outOfReach`.

    Args:
        x_background_read (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScheduledWorkflows]
     """


    kwargs = _get_kwargs(
        x_background_read=x_background_read,

    )

    response = await client.get_async_httpx_client().request(
        **kwargs
    )

    return _build_response(client=client, response=response)

async def asyncio(
    *,
    client: AuthenticatedClient,
    x_background_read: str | Unset = UNSET,

) -> Error | ScheduledWorkflows | None:
    """ List every scheduled workflow with its last and next run

     Every workflow with a schedule on the default branch of a tracked
    repository, on both forges, with or without a webhook. A repository
    ignored for pull requests, or no longer tracked, is left out.

    The server collects this in the background, within each forge's request
    budget, so this request reads no repository from a forge. A GitHub App
    installation's permissions may be asked for, to fill `runByHand`. A
    read carrying `X-Background-Read` asks for none, and says a run by
    hand is available without that check. A workflow that was deleted
    drops out on the next read. A repository with no scheduled workflow is
    not listed again until its default branch moves, or after an hour where
    the forge doesn't say which commit that is.

    `nextRunAt` is worked out from the cron lines. Neither forge gives it,
    and a forge may start a run late or skip it.

    On Forgejo the last run is looked for among the workflow's newest 150
    runs. An older one is reported as `outOfReach`.

    Args:
        x_background_read (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScheduledWorkflows
     """


    return (await asyncio_detailed(
        client=client,
x_background_read=x_background_read,

    )).parsed
