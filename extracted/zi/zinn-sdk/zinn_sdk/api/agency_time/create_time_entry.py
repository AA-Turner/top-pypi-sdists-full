from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.time_entry import TimeEntry
from ...models.time_entry_create import TimeEntryCreate
from ...types import Response


def _get_kwargs(
    *,
    body: TimeEntryCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/time/entries",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TimeEntry | None:
    if response.status_code == 201:
        response_201 = TimeEntry.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TimeEntry]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeEntryCreate,
) -> Response[Error | TimeEntry]:
    """Log time.

     `minutes` is an integer, 1..1440. Requires `agency.time.log` for your own time, or
    `agency.time.manage` to pass `user_id` and log on somebody else's behalf.

    If this client's billing schedule is *"invoice straight away"*, logging arms it and starts the
    billing workflow immediately — the invoice is raised in seconds rather than at the next sweep,
    without the invoicing call ever sitting in this request.

    Args:
        body (TimeEntryCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeEntry]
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
    body: TimeEntryCreate,
) -> Error | TimeEntry | None:
    """Log time.

     `minutes` is an integer, 1..1440. Requires `agency.time.log` for your own time, or
    `agency.time.manage` to pass `user_id` and log on somebody else's behalf.

    If this client's billing schedule is *"invoice straight away"*, logging arms it and starts the
    billing workflow immediately — the invoice is raised in seconds rather than at the next sweep,
    without the invoicing call ever sitting in this request.

    Args:
        body (TimeEntryCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeEntry
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TimeEntryCreate,
) -> Response[Error | TimeEntry]:
    """Log time.

     `minutes` is an integer, 1..1440. Requires `agency.time.log` for your own time, or
    `agency.time.manage` to pass `user_id` and log on somebody else's behalf.

    If this client's billing schedule is *"invoice straight away"*, logging arms it and starts the
    billing workflow immediately — the invoice is raised in seconds rather than at the next sweep,
    without the invoicing call ever sitting in this request.

    Args:
        body (TimeEntryCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TimeEntry]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TimeEntryCreate,
) -> Error | TimeEntry | None:
    """Log time.

     `minutes` is an integer, 1..1440. Requires `agency.time.log` for your own time, or
    `agency.time.manage` to pass `user_id` and log on somebody else's behalf.

    If this client's billing schedule is *"invoice straight away"*, logging arms it and starts the
    billing workflow immediately — the invoice is raised in seconds rather than at the next sweep,
    without the invoicing call ever sitting in this request.

    Args:
        body (TimeEntryCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TimeEntry
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
