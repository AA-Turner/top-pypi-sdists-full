from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_site_cleaner_jobs_response_200 import AdminListSiteCleanerJobsResponse200
from ...models.admin_list_site_cleaner_jobs_state import AdminListSiteCleanerJobsState
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: AdminListSiteCleanerJobsState | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/site-cleaner/jobs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminListSiteCleanerJobsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminListSiteCleanerJobsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminListSiteCleanerJobsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListSiteCleanerJobsState | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminListSiteCleanerJobsResponse200 | Error]:
    """List Site Cleaner jobs across the estate (staff).

     The latest Site Cleaner jobs on every account, newest first, for staff to follow cleans, roll-backs
    and failures (s1014 B01). Filter by `state`. Requires staff `fleet.view`.

    Args:
        state (AdminListSiteCleanerJobsState | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListSiteCleanerJobsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListSiteCleanerJobsState | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminListSiteCleanerJobsResponse200 | Error | None:
    """List Site Cleaner jobs across the estate (staff).

     The latest Site Cleaner jobs on every account, newest first, for staff to follow cleans, roll-backs
    and failures (s1014 B01). Filter by `state`. Requires staff `fleet.view`.

    Args:
        state (AdminListSiteCleanerJobsState | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListSiteCleanerJobsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        state=state,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListSiteCleanerJobsState | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminListSiteCleanerJobsResponse200 | Error]:
    """List Site Cleaner jobs across the estate (staff).

     The latest Site Cleaner jobs on every account, newest first, for staff to follow cleans, roll-backs
    and failures (s1014 B01). Filter by `state`. Requires staff `fleet.view`.

    Args:
        state (AdminListSiteCleanerJobsState | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListSiteCleanerJobsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        state=state,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: AdminListSiteCleanerJobsState | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminListSiteCleanerJobsResponse200 | Error | None:
    """List Site Cleaner jobs across the estate (staff).

     The latest Site Cleaner jobs on every account, newest first, for staff to follow cleans, roll-backs
    and failures (s1014 B01). Filter by `state`. Requires staff `fleet.view`.

    Args:
        state (AdminListSiteCleanerJobsState | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListSiteCleanerJobsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
            limit=limit,
        )
    ).parsed
