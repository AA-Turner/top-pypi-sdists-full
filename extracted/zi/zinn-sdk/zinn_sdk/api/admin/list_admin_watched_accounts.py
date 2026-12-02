from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_watched_account_list import AdminWatchedAccountList
from ...models.error import Error
from ...models.list_admin_watched_accounts_status import ListAdminWatchedAccountsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: ListAdminWatchedAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/watched-accounts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminWatchedAccountList | Error | None:
    if response.status_code == 200:
        response_200 = AdminWatchedAccountList.from_dict(response.json())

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
) -> Response[AdminWatchedAccountList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminWatchedAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminWatchedAccountList | Error]:
    """Accounts watched because they are linked to a banned account (staff).

     docs/1174 §3.7 (owner ruling 2026-11-13). Every account the hostile-account detector linked to a
    banned account (a `banned_ip` / `banned_fingerprint` signal) is watched automatically: what it
    publishes (a site created, deployed, renamed or reactivated, a domain connected, site content
    changed) is scanned for phishing at once and every watched site is re-read every 15 minutes; a
    medium or high reading pages staff. Each row carries the linked banned account, its ban reason and
    date, the evidence (signal, weight) and the most recent scans. A watch never bans, suspends or
    changes anything the customer sees, and ends by itself when the linked ban is lifted. Most recently
    changed first; `status` filters (`watching`, `ended`). Requires `abuse.view`.

    Args:
        status (ListAdminWatchedAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminWatchedAccountList | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminWatchedAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminWatchedAccountList | Error | None:
    """Accounts watched because they are linked to a banned account (staff).

     docs/1174 §3.7 (owner ruling 2026-11-13). Every account the hostile-account detector linked to a
    banned account (a `banned_ip` / `banned_fingerprint` signal) is watched automatically: what it
    publishes (a site created, deployed, renamed or reactivated, a domain connected, site content
    changed) is scanned for phishing at once and every watched site is re-read every 15 minutes; a
    medium or high reading pages staff. Each row carries the linked banned account, its ban reason and
    date, the evidence (signal, weight) and the most recent scans. A watch never bans, suspends or
    changes anything the customer sees, and ends by itself when the linked ban is lifted. Most recently
    changed first; `status` filters (`watching`, `ended`). Requires `abuse.view`.

    Args:
        status (ListAdminWatchedAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminWatchedAccountList | Error
    """

    return sync_detailed(
        client=client,
        status=status,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminWatchedAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminWatchedAccountList | Error]:
    """Accounts watched because they are linked to a banned account (staff).

     docs/1174 §3.7 (owner ruling 2026-11-13). Every account the hostile-account detector linked to a
    banned account (a `banned_ip` / `banned_fingerprint` signal) is watched automatically: what it
    publishes (a site created, deployed, renamed or reactivated, a domain connected, site content
    changed) is scanned for phishing at once and every watched site is re-read every 15 minutes; a
    medium or high reading pages staff. Each row carries the linked banned account, its ban reason and
    date, the evidence (signal, weight) and the most recent scans. A watch never bans, suspends or
    changes anything the customer sees, and ends by itself when the linked ban is lifted. Most recently
    changed first; `status` filters (`watching`, `ended`). Requires `abuse.view`.

    Args:
        status (ListAdminWatchedAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminWatchedAccountList | Error]
    """

    kwargs = _get_kwargs(
        status=status,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminWatchedAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminWatchedAccountList | Error | None:
    """Accounts watched because they are linked to a banned account (staff).

     docs/1174 §3.7 (owner ruling 2026-11-13). Every account the hostile-account detector linked to a
    banned account (a `banned_ip` / `banned_fingerprint` signal) is watched automatically: what it
    publishes (a site created, deployed, renamed or reactivated, a domain connected, site content
    changed) is scanned for phishing at once and every watched site is re-read every 15 minutes; a
    medium or high reading pages staff. Each row carries the linked banned account, its ban reason and
    date, the evidence (signal, weight) and the most recent scans. A watch never bans, suspends or
    changes anything the customer sees, and ends by itself when the linked ban is lifted. Most recently
    changed first; `status` filters (`watching`, `ended`). Requires `abuse.view`.

    Args:
        status (ListAdminWatchedAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminWatchedAccountList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
