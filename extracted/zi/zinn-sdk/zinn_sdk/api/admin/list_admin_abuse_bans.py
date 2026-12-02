from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_abuse_ban_list import AdminAbuseBanList
from ...models.error import Error
from ...models.list_admin_abuse_bans_active import ListAdminAbuseBansActive
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    active: ListAdminAbuseBansActive | Unset = ListAdminAbuseBansActive.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_active: str | Unset = UNSET
    if not isinstance(active, Unset):
        json_active = active.value

    params["active"] = json_active

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/abuse-bans",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminAbuseBanList | Error | None:
    if response.status_code == 200:
        response_200 = AdminAbuseBanList.from_dict(response.json())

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
) -> Response[AdminAbuseBanList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    active: ListAdminAbuseBansActive | Unset = ListAdminAbuseBansActive.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminAbuseBanList | Error]:
    """Abuse bans, newest first (staff).

     Each ban names the account, the reason, who banned it and the identifier KINDS it remembers with how
    many of each - never an identifier. Requires `abuse.view`.

    Args:
        active (ListAdminAbuseBansActive | Unset):  Default: ListAdminAbuseBansActive.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseBanList | Error]
    """

    kwargs = _get_kwargs(
        active=active,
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
    active: ListAdminAbuseBansActive | Unset = ListAdminAbuseBansActive.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminAbuseBanList | Error | None:
    """Abuse bans, newest first (staff).

     Each ban names the account, the reason, who banned it and the identifier KINDS it remembers with how
    many of each - never an identifier. Requires `abuse.view`.

    Args:
        active (ListAdminAbuseBansActive | Unset):  Default: ListAdminAbuseBansActive.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseBanList | Error
    """

    return sync_detailed(
        client=client,
        active=active,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    active: ListAdminAbuseBansActive | Unset = ListAdminAbuseBansActive.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminAbuseBanList | Error]:
    """Abuse bans, newest first (staff).

     Each ban names the account, the reason, who banned it and the identifier KINDS it remembers with how
    many of each - never an identifier. Requires `abuse.view`.

    Args:
        active (ListAdminAbuseBansActive | Unset):  Default: ListAdminAbuseBansActive.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminAbuseBanList | Error]
    """

    kwargs = _get_kwargs(
        active=active,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    active: ListAdminAbuseBansActive | Unset = ListAdminAbuseBansActive.ALL,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminAbuseBanList | Error | None:
    """Abuse bans, newest first (staff).

     Each ban names the account, the reason, who banned it and the identifier KINDS it remembers with how
    many of each - never an identifier. Requires `abuse.view`.

    Args:
        active (ListAdminAbuseBansActive | Unset):  Default: ListAdminAbuseBansActive.ALL.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminAbuseBanList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            active=active,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
