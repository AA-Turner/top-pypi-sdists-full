from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.backup_fleet_page import BackupFleetPage
from ...models.error import Error
from ...models.list_backup_fleet_state import ListBackupFleetState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    state: ListBackupFleetState | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/backups/sites",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BackupFleetPage | Error | None:
    if response.status_code == 200:
        response_200 = BackupFleetPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[BackupFleetPage | Error]:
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
    org_id: UUID | Unset = UNSET,
    state: ListBackupFleetState | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[BackupFleetPage | Error]:
    """Every site in scope with its backup state (the Backups hub table).

     One call for the whole fleet table on the Backups hub: per site, the last stored backup (time and
    size), the newest finished attempt and how it ended, whether a backup is running now, and the newest
    restore test. Each value is a database read on the per-site backup index, so a page costs one query
    whatever the fleet size and never calls a hosting adapter or storage. The site set and the `org_id`
    narrowing are the site list's own. `state` is `running` (an attempt is in flight), `failed` (the
    newest finished attempt failed), `never` (no stored backup yet) or `ok`; filter with `state`.
    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListBackupFleetState | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BackupFleetPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        state=state,
        x_zinn_org=x_zinn_org,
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
    org_id: UUID | Unset = UNSET,
    state: ListBackupFleetState | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> BackupFleetPage | Error | None:
    """Every site in scope with its backup state (the Backups hub table).

     One call for the whole fleet table on the Backups hub: per site, the last stored backup (time and
    size), the newest finished attempt and how it ended, whether a backup is running now, and the newest
    restore test. Each value is a database read on the per-site backup index, so a page costs one query
    whatever the fleet size and never calls a hosting adapter or storage. The site set and the `org_id`
    narrowing are the site list's own. `state` is `running` (an attempt is in flight), `failed` (the
    newest finished attempt failed), `never` (no stored backup yet) or `ok`; filter with `state`.
    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListBackupFleetState | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BackupFleetPage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        state=state,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    state: ListBackupFleetState | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[BackupFleetPage | Error]:
    """Every site in scope with its backup state (the Backups hub table).

     One call for the whole fleet table on the Backups hub: per site, the last stored backup (time and
    size), the newest finished attempt and how it ended, whether a backup is running now, and the newest
    restore test. Each value is a database read on the per-site backup index, so a page costs one query
    whatever the fleet size and never calls a hosting adapter or storage. The site set and the `org_id`
    narrowing are the site list's own. `state` is `running` (an attempt is in flight), `failed` (the
    newest finished attempt failed), `never` (no stored backup yet) or `ok`; filter with `state`.
    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListBackupFleetState | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BackupFleetPage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        state=state,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    state: ListBackupFleetState | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> BackupFleetPage | Error | None:
    """Every site in scope with its backup state (the Backups hub table).

     One call for the whole fleet table on the Backups hub: per site, the last stored backup (time and
    size), the newest finished attempt and how it ended, whether a backup is running now, and the newest
    restore test. Each value is a database read on the per-site backup index, so a page costs one query
    whatever the fleet size and never calls a hosting adapter or storage. The site set and the `org_id`
    narrowing are the site list's own. `state` is `running` (an attempt is in flight), `failed` (the
    newest finished attempt failed), `never` (no stored backup yet) or `ok`; filter with `state`.
    Requires `sites.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (ListBackupFleetState | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BackupFleetPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            state=state,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
