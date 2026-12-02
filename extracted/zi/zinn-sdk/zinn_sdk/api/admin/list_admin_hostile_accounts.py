from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_hostile_case_list import AdminHostileCaseList
from ...models.error import Error
from ...models.list_admin_hostile_accounts_status import ListAdminHostileAccountsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    status: ListAdminHostileAccountsStatus | Unset = UNSET,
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
        "url": "/v1/admin/hostile-accounts",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminHostileCaseList | Error | None:
    if response.status_code == 200:
        response_200 = AdminHostileCaseList.from_dict(response.json())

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
) -> Response[AdminHostileCaseList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    status: ListAdminHostileAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminHostileCaseList | Error]:
    """Hostile-account cases, most recently changed first (staff).

     docs/1174. One case per account the hostile-account sweep scored at or above the flag line (40): its
    score, the signals behind it (kind, weight, one-line summary), whether it was contained
    automatically (score 80 or more) and what containment took (counts of revoked keys, suspended sites,
    blocked IPs). A paying or fenced account is only ever flagged and carries `protected_reason`.
    E-mails are masked; no IP is returned. `status=open` returns flagged and contained cases. Requires
    `abuse.view`.

    Args:
        status (ListAdminHostileAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminHostileCaseList | Error]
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
    status: ListAdminHostileAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminHostileCaseList | Error | None:
    """Hostile-account cases, most recently changed first (staff).

     docs/1174. One case per account the hostile-account sweep scored at or above the flag line (40): its
    score, the signals behind it (kind, weight, one-line summary), whether it was contained
    automatically (score 80 or more) and what containment took (counts of revoked keys, suspended sites,
    blocked IPs). A paying or fenced account is only ever flagged and carries `protected_reason`.
    E-mails are masked; no IP is returned. `status=open` returns flagged and contained cases. Requires
    `abuse.view`.

    Args:
        status (ListAdminHostileAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminHostileCaseList | Error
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
    status: ListAdminHostileAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminHostileCaseList | Error]:
    """Hostile-account cases, most recently changed first (staff).

     docs/1174. One case per account the hostile-account sweep scored at or above the flag line (40): its
    score, the signals behind it (kind, weight, one-line summary), whether it was contained
    automatically (score 80 or more) and what containment took (counts of revoked keys, suspended sites,
    blocked IPs). A paying or fenced account is only ever flagged and carries `protected_reason`.
    E-mails are masked; no IP is returned. `status=open` returns flagged and contained cases. Requires
    `abuse.view`.

    Args:
        status (ListAdminHostileAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminHostileCaseList | Error]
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
    status: ListAdminHostileAccountsStatus | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminHostileCaseList | Error | None:
    """Hostile-account cases, most recently changed first (staff).

     docs/1174. One case per account the hostile-account sweep scored at or above the flag line (40): its
    score, the signals behind it (kind, weight, one-line summary), whether it was contained
    automatically (score 80 or more) and what containment took (counts of revoked keys, suspended sites,
    blocked IPs). A paying or fenced account is only ever flagged and carries `protected_reason`.
    E-mails are masked; no IP is returned. `status=open` returns flagged and contained cases. Requires
    `abuse.view`.

    Args:
        status (ListAdminHostileAccountsStatus | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminHostileCaseList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            status=status,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
