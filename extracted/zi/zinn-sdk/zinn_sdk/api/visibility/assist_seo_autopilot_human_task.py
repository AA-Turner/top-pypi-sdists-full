from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.seo_autopilot_listing import SeoAutopilotListing
from ...types import Response


def _get_kwargs(
    task_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/seo-autopilot/human-tasks/{task_id}/assist".format(
            task_id=quote(str(task_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SeoAutopilotListing | None:
    if response.status_code == 200:
        response_200 = SeoAutopilotListing.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SeoAutopilotListing]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoAutopilotListing]:
    """Do it for me; our team takes the step over.

     "Do it for me". Only for a step with `can_assist` (a phone code, answered on the number we rent per
    brand); the step moves to our team's assisted queue and the listing shows "We're on it" with
    `team_task.reason` `assisted`. No charge. `409 assist_not_possible` for a postcard or video, `409
    task_closed` once closed, `404` for another organisation's step or one our team already holds.
    Audit-logged.

    Args:
        task_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotListing]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoAutopilotListing | None:
    """Do it for me; our team takes the step over.

     "Do it for me". Only for a step with `can_assist` (a phone code, answered on the number we rent per
    brand); the step moves to our team's assisted queue and the listing shows "We're on it" with
    `team_task.reason` `assisted`. No charge. `409 assist_not_possible` for a postcard or video, `409
    task_closed` once closed, `404` for another organisation's step or one our team already holds.
    Audit-logged.

    Args:
        task_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotListing
    """

    return sync_detailed(
        task_id=task_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SeoAutopilotListing]:
    """Do it for me; our team takes the step over.

     "Do it for me". Only for a step with `can_assist` (a phone code, answered on the number we rent per
    brand); the step moves to our team's assisted queue and the listing shows "We're on it" with
    `team_task.reason` `assisted`. No charge. `409 assist_not_possible` for a postcard or video, `409
    task_closed` once closed, `404` for another organisation's step or one our team already holds.
    Audit-logged.

    Args:
        task_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SeoAutopilotListing]
    """

    kwargs = _get_kwargs(
        task_id=task_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    task_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SeoAutopilotListing | None:
    """Do it for me; our team takes the step over.

     "Do it for me". Only for a step with `can_assist` (a phone code, answered on the number we rent per
    brand); the step moves to our team's assisted queue and the listing shows "We're on it" with
    `team_task.reason` `assisted`. No charge. `409 assist_not_possible` for a postcard or video, `409
    task_closed` once closed, `404` for another organisation's step or one our team already holds.
    Audit-logged.

    Args:
        task_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SeoAutopilotListing
    """

    return (
        await asyncio_detailed(
            task_id=task_id,
            client=client,
        )
    ).parsed
