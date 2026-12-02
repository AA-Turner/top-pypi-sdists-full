from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_site_migrations_response_200 import AdminListSiteMigrationsResponse200
from ...models.admin_list_site_migrations_status import AdminListSiteMigrationsStatus
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: AdminListSiteMigrationsStatus | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/site-migrations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminListSiteMigrationsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminListSiteMigrationsResponse200.from_dict(response.json())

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
) -> Response[AdminListSiteMigrationsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListSiteMigrationsStatus | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminListSiteMigrationsResponse200 | Error]:
    """List customers' site migrations with their diagnosis (staff).

     Inbound site migrations on every account, newest first, each with the diagnosis the AI ticket agent
    reads: state, failed items (a sample and the exact count), the workflow's own status for an active
    one, whether it is stalled (active, untouched for 30 minutes, no running workflow) and who acts
    (`customer`, `staff` or `support`). `status` filters by the job's status, or `open` (not finished) /
    `stalled`. No source password or username is ever returned. Requires staff `tickets.view` (L37,
    s1014).

    Args:
        status (AdminListSiteMigrationsStatus | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListSiteMigrationsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListSiteMigrationsStatus | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminListSiteMigrationsResponse200 | Error | None:
    """List customers' site migrations with their diagnosis (staff).

     Inbound site migrations on every account, newest first, each with the diagnosis the AI ticket agent
    reads: state, failed items (a sample and the exact count), the workflow's own status for an active
    one, whether it is stalled (active, untouched for 30 minutes, no running workflow) and who acts
    (`customer`, `staff` or `support`). `status` filters by the job's status, or `open` (not finished) /
    `stalled`. No source password or username is ever returned. Requires staff `tickets.view` (L37,
    s1014).

    Args:
        status (AdminListSiteMigrationsStatus | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListSiteMigrationsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        status=status,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListSiteMigrationsStatus | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminListSiteMigrationsResponse200 | Error]:
    """List customers' site migrations with their diagnosis (staff).

     Inbound site migrations on every account, newest first, each with the diagnosis the AI ticket agent
    reads: state, failed items (a sample and the exact count), the workflow's own status for an active
    one, whether it is stalled (active, untouched for 30 minutes, no running workflow) and who acts
    (`customer`, `staff` or `support`). `status` filters by the job's status, or `open` (not finished) /
    `stalled`. No source password or username is ever returned. Requires staff `tickets.view` (L37,
    s1014).

    Args:
        status (AdminListSiteMigrationsStatus | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListSiteMigrationsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: AdminListSiteMigrationsStatus | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminListSiteMigrationsResponse200 | Error | None:
    """List customers' site migrations with their diagnosis (staff).

     Inbound site migrations on every account, newest first, each with the diagnosis the AI ticket agent
    reads: state, failed items (a sample and the exact count), the workflow's own status for an active
    one, whether it is stalled (active, untouched for 30 minutes, no running workflow) and who acts
    (`customer`, `staff` or `support`). `status` filters by the job's status, or `open` (not finished) /
    `stalled`. No source password or username is ever returned. Requires staff `tickets.view` (L37,
    s1014).

    Args:
        status (AdminListSiteMigrationsStatus | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListSiteMigrationsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            limit=limit,
        )
    ).parsed
